from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

detail_pembelian_bp = Blueprint("detailpembelian", __name__, url_prefix="/detailpembelian")


@detail_pembelian_bp.before_request
def detail_pembelian_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp

# ======================================================
# GET DETAIL PEMBELIAN
# ======================================================
@detail_pembelian_bp.get("/")
@require_role("admin", "kasir")
def get_all_detail_pembelian():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT dp.id_detail_pembelian, dp.id_pembelian, p.kode_pembelian,
               dp.id_produk, pr.nama_produk, dp.jumlah, dp.harga_beli, dp.subtotal
        FROM DetailPembelian dp
        JOIN Pembelian p ON dp.id_pembelian = p.id_pembelian
        JOIN Produk pr ON dp.id_produk = pr.id_produk
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    data = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(data)


# ======================================================
# TAMBAH DETAIL PEMBELIAN + AUTO TAMBAH STOK PRODUK
# ======================================================
@detail_pembelian_bp.post("/")
@require_role("admin", "kasir")
def tambah_detail_pembelian():
    data = request.get_json()

    required = ["id_pembelian", "id_produk", "jumlah", "harga_beli"]
    for r in required:
        if r not in data:
            return jsonify({"error": f"{r} wajib diisi"}), 400

    cursor = conn.cursor()

    try:
        subtotal = data["jumlah"] * data["harga_beli"]

        cursor.execute("""
            INSERT INTO DetailPembelian (id_pembelian, id_produk, jumlah, harga_beli, subtotal)
            VALUES (?, ?, ?, ?, ?)
        """, (data["id_pembelian"], data["id_produk"], data["jumlah"], data["harga_beli"], subtotal))

        conn.commit()

        # ambil ID yang baru saja dibuat
        cursor.execute("SELECT TOP 1 * FROM DetailPembelian ORDER BY id_detail_pembelian DESC")
        row = cursor.fetchone()

        cols = [c[0] for c in cursor.description]
        result = {cols[i]: row[i] for i in range(len(cols))}

        # update stok produk
        cursor.execute("""
            UPDATE Produk SET stok = stok + ?
            WHERE id_produk = ?
        """, (data["jumlah"], data["id_produk"]))
        conn.commit()

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": "Gagal menambah detail pembelian", "detail": str(e)}), 500

    cursor.close()
    return jsonify(result), 201
