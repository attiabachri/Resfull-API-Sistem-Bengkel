from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

pembelian_bp = Blueprint("pembelian", __name__, url_prefix="/pembelian")

@pembelian_bp.before_request
def pembelian_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp

# ======================================================
# GET ALL PEMBELIAN
# ======================================================
@pembelian_bp.get("/")
@require_role("admin", "kasir")
def get_all_pembelian():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.id_pembelian, p.kode_pembelian, p.tanggal_pembelian, p.total_biaya,
               s.nama_supplier
        FROM Pembelian p
        JOIN Supplier s ON p.id_supplier = s.id_supplier
        WHERE p.is_deleted = 0
        ORDER BY p.id_pembelian DESC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    data = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(data)


# ======================================================
# GET DETAIL PEMBELIAN BY ID
# ======================================================
@pembelian_bp.get("/<int:id_pembelian>")
@require_role("admin", "kasir")
def get_pembelian(id_pembelian):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM Pembelian WHERE id_pembelian=? AND is_deleted=0
    """, (id_pembelian,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        return jsonify({"error": "Pembelian tidak ditemukan"}), 404

    cols = [c[0] for c in cursor.description]
    data = {cols[i]: row[i] for i in range(len(cols))}
    cursor.close()
    return jsonify(data)


# ======================================================
# TAMBAH PEMBELIAN (HEADER)
# ======================================================
@pembelian_bp.post("/")
@require_role("admin", "kasir")
def tambah_pembelian():
    data = request.get_json()
    required = ["kode_pembelian", "id_supplier", "total_biaya"]
    for f in required:
        if f not in data:
            return jsonify({"error": f"{f} wajib diisi"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO Pembelian (kode_pembelian, id_supplier, total_biaya)
            OUTPUT INSERTED.*
            VALUES (?, ?, ?)
        """, (
            data["kode_pembelian"],
            data["id_supplier"],
            data["total_biaya"]
        ))
        row = cursor.fetchone()
        conn.commit()

        cols = [c[0] for c in cursor.description]
        result = {cols[i]: row[i] for i in range(len(cols))}

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": "Gagal menambah pembelian", "detail": str(e)}), 500

    cursor.close()
    return jsonify(result), 201


# ======================================================
# UPDATE PEMBELIAN (HEADER)
# ======================================================
@pembelian_bp.put("/")
@require_role("admin")
def update_pembelian():
    data = request.get_json()
    if "id_pembelian" not in data:
        return jsonify({"error": "id_pembelian wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Pembelian
            SET kode_pembelian=?, id_supplier=?, total_biaya=?
            WHERE id_pembelian=? AND is_deleted=0
        """, (
            data.get("kode_pembelian"),
            data.get("id_supplier"),
            data.get("total_biaya"),
            data["id_pembelian"]
        ))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Pembelian tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Pembelian berhasil diperbarui"}), 200


# ======================================================
# SOFT DELETE PEMBELIAN
# ======================================================
@pembelian_bp.delete("/")
@require_role("admin")
def delete_pembelian():
    data = request.get_json()
    if "id_pembelian" not in data:
        return jsonify({"error": "id_pembelian wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Pembelian SET is_deleted=1 WHERE id_pembelian=?", (data["id_pembelian"],))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Pembelian tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Pembelian berhasil dinonaktifkan"}), 200
