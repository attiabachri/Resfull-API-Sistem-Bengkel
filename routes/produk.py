from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

produk_bp = Blueprint("produk", __name__, url_prefix="/produk")

@produk_bp.before_request
def produk_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp

# =========================
# GET ALL PRODUK
# =========================
@produk_bp.get("/")
@require_role("admin", "kasir")
def get_all_produk():
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Produk WHERE is_deleted = 0 ORDER BY id_produk DESC")
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    result = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(result)


# =========================
# GET PRODUK BY ID
# =========================
@produk_bp.get("/<int:id_produk>")
@require_role("admin", "kasir")
def get_produk(id_produk):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Produk WHERE id_produk=? AND is_deleted = 0", (id_produk,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        return jsonify({"error": "Produk tidak ditemukan"}), 404

    cols = [c[0] for c in cursor.description]
    result = {cols[i]: row[i] for i in range(len(cols))}
    cursor.close()
    return jsonify(result)


# =========================
# CREATE PRODUK
# =========================
@produk_bp.post("/")
@require_role("admin", "kasir")
def tambah_produk():
    data = request.get_json()
    required = ['nama_produk', 'kategori', 'merek', 'harga', 'stok']
    for field in required:
        if field not in data:
            return jsonify({"error": f"{field} wajib diisi"}), 400

    cursor = conn.cursor()
    try:
        # Ambil kode terakhir PRDxxx
        cursor.execute("SELECT TOP 1 kode_produk FROM Produk ORDER BY id_produk DESC")
        last = cursor.fetchone()
        if last and last[0].startswith("PRD"):
            nomor = int(last[0][3:]) + 1
            kode_baru = f"PRD{nomor:03d}"
        else:
            kode_baru = "PRD001"

        cursor.execute("""
            INSERT INTO Produk (kode_produk, nama_produk, kategori, merek, harga, stok)
            OUTPUT INSERTED.*
            VALUES (?, ?, ?, ?, ?, ?)
        """, (kode_baru, data['nama_produk'], data['kategori'], data['merek'], data['harga'], data['stok']))

        row = cursor.fetchone()
        conn.commit()
        cols = [c[0] for c in cursor.description]
        result = {cols[i]: row[i] for i in range(len(cols))}
    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": "Gagal menambahkan produk", "detail": str(e)}), 500

    cursor.close()
    return jsonify(result), 201


# =========================
# UPDATE PRODUK
# =========================
@produk_bp.put("/")
@require_role("admin", "kasir")
def update_produk():
    data = request.get_json()
    if "id_produk" not in data:
        return jsonify({"error": "id_produk wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Produk SET nama_produk=?, kategori=?, merek=?, harga=?, stok=?
            WHERE id_produk=? AND is_deleted=0
        """, (
            data.get('nama_produk'),
            data.get('kategori'),
            data.get('merek'),
            data.get('harga'),
            data.get('stok'),
            data['id_produk']
        ))
        conn.commit()
        if cursor.rowcount == 0:
            return jsonify({"error": "Produk tidak ditemukan"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Produk berhasil diperbarui"}), 200


# =========================
# DELETE PRODUK (SOFT DELETE)
# =========================
@produk_bp.delete("/")
@require_role("admin", "kasir")
def hapus_produk():
    data = request.get_json()
    if "id_produk" not in data:
        return jsonify({"error": "id_produk wajib ada"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE Produk SET is_deleted = 1
            WHERE id_produk=? AND is_deleted=0
        """, (data["id_produk"],))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Produk tidak ditemukan atau sudah nonaktif"}), 404

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    return jsonify({"msg": "Produk berhasil dinonaktifkan"}), 200
