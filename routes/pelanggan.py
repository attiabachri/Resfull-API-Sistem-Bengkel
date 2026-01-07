from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

pelanggan_bp = Blueprint("pelanggan", __name__, url_prefix="/pelanggan")

@pelanggan_bp.before_request
def pelanggan_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp

# =========================
# GET ALL PELANGGAN
# =========================
@pelanggan_bp.get("/")
@require_role("admin", "kasir", "mekanik", "owner")
def get_all_pelanggan():
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Pelanggan WHERE is_deleted=0 ORDER BY id_pelanggan DESC")
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    data = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(data)


# =========================
# GET PELANGGAN BY ID
# =========================
@pelanggan_bp.get("/<int:id_pelanggan>")
@require_role("admin", "kasir", "mekanik", "owner")
def get_pelanggan(id_pelanggan):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Pelanggan WHERE id_pelanggan=? AND is_deleted=0", (id_pelanggan,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        return jsonify({"error": "Pelanggan tidak ditemukan"}), 404

    cols = [c[0] for c in cursor.description]
    data = {cols[i]: row[i] for i in range(len(cols))}
    cursor.close()
    return jsonify(data)


# =========================
# CREATE PELANGGAN
# =========================
@pelanggan_bp.post("/")
@require_role("admin", "kasir")
def tambah_pelanggan():
    data = request.get_json()
    required = ['kode_pelanggan', 'nama_pelanggan']
    for f in required:
        if f not in data:
            return jsonify({"error": f"{f} wajib diisi"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO Pelanggan (kode_pelanggan, nama_pelanggan, no_hp, alamat, email)
            OUTPUT INSERTED.*
            VALUES (?, ?, ?, ?, ?)
        """, (
            data['kode_pelanggan'],
            data['nama_pelanggan'],
            data.get('no_hp'),
            data.get('alamat'),
            data.get('email')
        ))
        row = cursor.fetchone()
        conn.commit()
        cols = [c[0] for c in cursor.description]
        result = {cols[i]: row[i] for i in range(len(cols))}
    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": "Gagal menambah pelanggan", "detail": str(e)}), 500

    cursor.close()
    return jsonify(result), 201


# =========================
# UPDATE PELANGGAN
# =========================
@pelanggan_bp.put("/")
@require_role("admin", "kasir")
def update_pelanggan():
    data = request.get_json()
    if "id_pelanggan" not in data:
        return jsonify({"error":"id_pelanggan wajib ada"}), 400

    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE Pelanggan
            SET kode_pelanggan=?, nama_pelanggan=?, no_hp=?, alamat=?, email=?
            WHERE id_pelanggan=? AND is_deleted=0
        """, (
            data.get("kode_pelanggan"),
            data.get("nama_pelanggan"),
            data.get("no_hp"),
            data.get("alamat"),
            data.get("email"),
            data['id_pelanggan']
        ))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Pelanggan tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Pelanggan berhasil diperbarui"}), 200


# =========================
# DELETE PELANGGAN (SOFT DELETE)
# =========================
@pelanggan_bp.delete("/")
@require_role("admin", "kasir")
def delete_pelanggan():
    data = request.get_json()
    if "id_pelanggan" not in data:
        return jsonify({"error":"id_pelanggan wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Pelanggan SET is_deleted=1 WHERE id_pelanggan=? AND is_deleted=0
        """, (data["id_pelanggan"],))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Pelanggan tidak ditemukan atau sudah dihapus"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg":"Pelanggan berhasil dinonaktifkan"}), 200
