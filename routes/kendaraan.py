from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

kendaraan_bp = Blueprint("kendaraan", __name__, url_prefix="/kendaraan")

@kendaraan_bp.before_request
def kendaraan_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp

# =========================
# GET ALL KENDARAAN
# =========================
@kendaraan_bp.get("/")
@require_role("admin", "kasir", "mekanik", "owner")
def get_all_kendaraan():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT k.id_kendaraan, k.id_pelanggan, p.nama_pelanggan,
               k.no_polisi, k.jenis, k.merek, k.model, k.tahun
        FROM Kendaraan k
        LEFT JOIN Pelanggan p ON k.id_pelanggan = p.id_pelanggan
        WHERE k.is_deleted = 0
        ORDER BY k.id_kendaraan DESC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    data = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(data)


# =========================
# GET KENDARAAN BY ID
# =========================
@kendaraan_bp.get("/<int:id_kendaraan>")
@require_role("admin", "kasir", "mekanik", "owner")
def get_kendaraan(id_kendaraan):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM Kendaraan WHERE id_kendaraan=? AND is_deleted=0
    """, (id_kendaraan,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        return jsonify({"error": "Kendaraan tidak ditemukan"}), 404

    cols = [c[0] for c in cursor.description]
    data = {cols[i]: row[i] for i in range(len(cols))}
    cursor.close()
    return jsonify(data)


# =========================
# CREATE KENDARAAN
# Kasir & Admin dapat input kendaraan baru pelanggan
# Mekanik tidak boleh input, hanya melihat
# =========================
@kendaraan_bp.post("/")
@require_role("admin", "kasir")
def tambah_kendaraan():
    data = request.get_json()
    required = ["id_pelanggan", "no_polisi"]
    for f in required:
        if f not in data:
            return jsonify({"error": f"{f} wajib diisi"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO Kendaraan (id_pelanggan, no_polisi, jenis, merek, model, tahun)
            OUTPUT INSERTED.*
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data["id_pelanggan"],
            data["no_polisi"],
            data.get("jenis"),
            data.get("merek"),
            data.get("model"),
            data.get("tahun")
        ))
        row = cursor.fetchone()
        conn.commit()

        cols = [c[0] for c in cursor.description]
        result = {cols[i]: row[i] for i in range(len(cols))}

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": "Gagal menambah kendaraan", "detail": str(e)}), 500

    cursor.close()
    return jsonify(result), 201


# =========================
# UPDATE KENDARAAN
# =========================
@kendaraan_bp.put("/")
@require_role("admin", "kasir")
def update_kendaraan():
    data = request.get_json()
    if "id_kendaraan" not in data:
        return jsonify({"error": "id_kendaraan wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Kendaraan
            SET id_pelanggan=?, no_polisi=?, jenis=?, merek=?, model=?, tahun=?
            WHERE id_kendaraan=? AND is_deleted=0
        """, (
            data.get("id_pelanggan"),
            data.get("no_polisi"),
            data.get("jenis"),
            data.get("merek"),
            data.get("model"),
            data.get("tahun"),
            data["id_kendaraan"]
        ))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Kendaraan tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Kendaraan berhasil diperbarui"}), 200


# =========================
# SOFT DELETE
# =========================
@kendaraan_bp.delete("/")
@require_role("admin", "kasir")
def delete_kendaraan():
    data = request.get_json()
    if "id_kendaraan" not in data:
        return jsonify({"error": "id_kendaraan wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Kendaraan SET is_deleted=1
            WHERE id_kendaraan=? AND is_deleted=0
        """, (data["id_kendaraan"],))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Kendaraan tidak ditemukan atau sudah dihapus"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Kendaraan berhasil dinonaktifkan"}), 200
