from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

transaksi_bp = Blueprint("transaksi", __name__, url_prefix="/transaksi")

@transaksi_bp.before_request
def transaksi_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp

# ======================================================
# GET ALL TRANSAKSI
# ======================================================
@transaksi_bp.get("/")
@require_role("admin", "kasir", "owner")
def get_all_transaksi():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT t.id_transaksi, t.kode_transaksi, t.tanggal_transaksi,
               p.nama_pelanggan, t.total_harga, t.metode_pembayaran
        FROM Transaksi t
        JOIN Pelanggan p ON t.id_pelanggan = p.id_pelanggan
        WHERE t.is_deleted = 0
        ORDER BY t.id_transaksi DESC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    data = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(data)


# ======================================================
# GET TRANSAKSI BY ID
# ======================================================
@transaksi_bp.get("/<int:id_transaksi>")
@require_role("admin", "kasir", "owner")
def get_transaksi(id_transaksi):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM Transaksi WHERE id_transaksi=? AND is_deleted=0
    """, (id_transaksi,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        return jsonify({"error": "Transaksi tidak ditemukan"}), 404

    cols = [c[0] for c in cursor.description]
    data = {cols[i]: row[i] for i in range(len(cols))}
    cursor.close()
    return jsonify(data)


# ======================================================
# CREATE TRANSAKSI (HEADER)
# ======================================================
@transaksi_bp.post("/")
@require_role("admin", "kasir")
def tambah_transaksi():
    data = request.get_json()
    required = ["kode_transaksi", "id_pelanggan", "total_harga", "metode_pembayaran"]
    for f in required:
        if f not in data:
            return jsonify({"error": f"{f} wajib diisi"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO Transaksi (kode_transaksi, id_pelanggan, id_kendaraan, total_harga, metode_pembayaran)
            OUTPUT INSERTED.*
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["kode_transaksi"],
            data["id_pelanggan"],
            data.get("id_kendaraan"),
            data["total_harga"],
            data["metode_pembayaran"]
        ))
        row = cursor.fetchone()
        conn.commit()

        cols = [c[0] for c in cursor.description]
        result = {cols[i]: row[i] for i in range(len(cols))}

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": "Gagal menambah transaksi", "detail": str(e)}), 500

    cursor.close()
    return jsonify(result), 201


# ======================================================
# UPDATE TRANSAKSI
# ======================================================
@transaksi_bp.put("/")
@require_role("admin")
def update_transaksi():
    data = request.get_json()
    if "id_transaksi" not in data:
        return jsonify({"error": "id_transaksi wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Transaksi
            SET kode_transaksi=?, id_pelanggan=?, id_kendaraan=?, total_harga=?, metode_pembayaran=?
            WHERE id_transaksi=? AND is_deleted=0
        """, (
            data.get("kode_transaksi"),
            data.get("id_pelanggan"),
            data.get("id_kendaraan"),
            data.get("total_harga"),
            data.get("metode_pembayaran"),
            data["id_transaksi"]
        ))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Transaksi tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Transaksi berhasil diperbarui"}), 200


# ======================================================
# SOFT DELETE TRANSAKSI
# ======================================================
@transaksi_bp.delete("/")
@require_role("admin")
def delete_transaksi():
    data = request.get_json()
    if "id_transaksi" not in data:
        return jsonify({"error": "id_transaksi wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Transaksi SET is_deleted=1 WHERE id_transaksi=?", (data["id_transaksi"],))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Transaksi tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Transaksi berhasil dinonaktifkan"}), 200
