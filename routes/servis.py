from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

servis_bp = Blueprint("servis", __name__, url_prefix="/servis")

@servis_bp.before_request
def servis_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp

# =========================
# GET ALL SERVIS
# =========================
@servis_bp.get("/")
@require_role("admin", "kasir", "mekanik", "owner")
def get_all_servis():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.id_servis, s.id_kendaraan, k.no_polisi, p.nama_pelanggan,
               s.id_karyawan, kr.nama AS nama_mekanik,
               s.keluhan, s.tindakan, s.biaya, s.status, s.tanggal_servis
        FROM Servis s
        JOIN Kendaraan k ON s.id_kendaraan = k.id_kendaraan
        JOIN Pelanggan p ON k.id_pelanggan = p.id_pelanggan
        JOIN Karyawan kr ON s.id_karyawan = kr.id_karyawan
        WHERE s.is_deleted = 0
        ORDER BY s.id_servis DESC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    data = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(data)


# =========================
# GET SERVIS BY ID
# =========================
@servis_bp.get("/<int:id_servis>")
@require_role("admin", "kasir", "mekanik", "owner")
def get_servis(id_servis):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM Servis WHERE id_servis=? AND is_deleted=0
    """, (id_servis,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        return jsonify({"error": "Servis tidak ditemukan"}), 404

    cols = [c[0] for c in cursor.description]
    data = {cols[i]: row[i] for i in range(len(cols))}
    cursor.close()
    return jsonify(data)


# =========================
# CREATE SERVIS (Mekanik / Kasir / Admin)
# Mekanik input data servis awal
# =========================
@servis_bp.post("/")
@require_role("admin", "kasir", "mekanik")
def tambah_servis():
    data = request.get_json()
    required = ["id_kendaraan", "id_karyawan", "keluhan"]
    for f in required:
        if f not in data:
            return jsonify({"error": f"{f} wajib diisi"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO Servis (id_kendaraan, id_karyawan, keluhan, tindakan, biaya, status)
            OUTPUT INSERTED.*
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data["id_kendaraan"],
            data["id_karyawan"],
            data["keluhan"],
            data.get("tindakan"),
            data.get("biaya", 0),
            data.get("status", "Proses")
        ))
        row = cursor.fetchone()
        conn.commit()

        cols = [c[0] for c in cursor.description]
        result = {cols[i]: row[i] for i in range(len(cols))}

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": "Gagal menambah servis", "detail": str(e)}), 500

    cursor.close()
    return jsonify(result), 201


# =========================
# UPDATE SERVIS
# Mekanik update tindakan + status
# Kasir bisa update biaya
# Admin full
# =========================
@servis_bp.put("/")
@require_role("admin", "kasir", "mekanik")
def update_servis():
    data = request.get_json()
    if "id_servis" not in data:
        return jsonify({"error": "id_servis wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Servis
            SET keluhan=?, tindakan=?, biaya=?, status=?
            WHERE id_servis=? AND is_deleted=0
        """, (
            data.get("keluhan"),
            data.get("tindakan"),
            data.get("biaya"),
            data.get("status", "Proses"),
            data["id_servis"]
        ))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Servis tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Servis berhasil diperbarui"}), 200


# =========================
# SOFT DELETE SERVIS
# =========================
@servis_bp.delete("/")
@require_role("admin")
def delete_servis():
    data = request.get_json()
    if "id_servis" not in data:
        return jsonify({"error": "id_servis wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Servis SET is_deleted=1 WHERE id_servis=?", (data["id_servis"],))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Servis tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Servis berhasil dinonaktifkan"}), 200
