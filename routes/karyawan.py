from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

karyawan_bp = Blueprint("karyawan", __name__, url_prefix="/karyawan")

@karyawan_bp.before_request
def karyawan_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp


@karyawan_bp.get("/")
@require_role("admin")
def daftar_karyawan():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id_karyawan, username, nama, role, tanggal_dibuat
        FROM Karyawan
        WHERE is_deleted = 0
        ORDER BY id_karyawan DESC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    result = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(result)


@karyawan_bp.get("/<int:id_karyawan>")
@require_role("admin")
def detail_karyawan(id_karyawan):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id_karyawan, username, nama, role, tanggal_dibuat
        FROM Karyawan
        WHERE id_karyawan = ? AND is_deleted = 0
    """, (id_karyawan,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        return jsonify({"error": "Karyawan tidak ditemukan"}), 404

    cols = [c[0] for c in cursor.description]
    data = {cols[i]: row[i] for i in range(len(cols))}
    cursor.close()
    return jsonify(data)


@karyawan_bp.put("/")
@require_role("admin")
def update_karyawan():
    data = request.get_json()
    if not data or "id_karyawan" not in data:
        return jsonify({"error": "id_karyawan wajib ada"}), 400

    id_karyawan = data["id_karyawan"]
    cursor = conn.cursor()

    cursor.execute("SELECT username, password_hash, nama, role FROM Karyawan WHERE id_karyawan=?", (id_karyawan,))
    existing = cursor.fetchone()
    if not existing:
        cursor.close()
        return jsonify({"error":"Karyawan tidak ditemukan"}), 404

    new_username = data.get("username", existing[0])
    new_password = data.get("password", existing[1])  # PLAIN
    new_nama = data.get("nama", existing[2])
    new_role = data.get("role", existing[3])

    try:
        cursor.execute("""
            UPDATE Karyawan SET username=?, password_hash=?, nama=?, role=?
            WHERE id_karyawan=?
        """, (new_username, new_password, new_nama, new_role, id_karyawan))
        conn.commit()
    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Karyawan berhasil diperbarui"}), 200


@karyawan_bp.delete("/")
@require_role("admin")
def hapus_karyawan():
    data = request.get_json()
    if not data or "id_karyawan" not in data:
        return jsonify({"error":"id_karyawan wajib ada"}), 400

    id_karyawan = data["id_karyawan"]
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM Karyawan WHERE id_karyawan=?", (id_karyawan,))
        conn.commit()
        deleted = cursor.rowcount
    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()

    if deleted == 0:
        return jsonify({"error":"Karyawan tidak ditemukan"}), 404

    return jsonify({"msg":"Karyawan berhasil dihapus"}), 200
