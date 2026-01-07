from flask import Blueprint, request, jsonify
from config import conn
from utils import require_role
from utils import jwt_extract, rate_limit, request_logger, require_json

detail_transaksi_bp = Blueprint("detailtransaksi", __name__, url_prefix="/detailtransaksi")

@detail_transaksi_bp.before_request
def detail_transaksi_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp
    resp = require_json()
    if resp: return resp

# ======================================================
# GET ALL DETAIL TRANSAKSI
# ======================================================
@detail_transaksi_bp.get("/")
@require_role("admin", "kasir", "owner")
def get_all_detail_transaksi():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT dt.id_detail, dt.id_transaksi, t.kode_transaksi,
               dt.id_produk, p.nama_produk, dt.jumlah, dt.harga_satuan, dt.subtotal
        FROM DetailTransaksi dt
        JOIN Transaksi t ON dt.id_transaksi = t.id_transaksi
        JOIN Produk p ON dt.id_produk = p.id_produk
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    data = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(data)


# ======================================================
# TAMBAH DETAIL TRANSAKSI + KURANGI STOK PRODUK
# ======================================================
@detail_transaksi_bp.post("/")
@require_role("admin", "kasir")
def tambah_detail_transaksi():
    data = request.get_json()

    required = ["id_transaksi", "id_produk", "jumlah", "harga_satuan"]
    for r in required:
        if r not in data:
            return jsonify({"error": f"{r} wajib diisi"}), 400

    cursor = conn.cursor()

    try:
        subtotal = data["jumlah"] * data["harga_satuan"]

        # Insert detail transaksi
        cursor.execute("""
            INSERT INTO DetailTransaksi (id_transaksi, id_produk, jumlah, harga_satuan, subtotal)
            VALUES (?, ?, ?, ?, ?)
        """, (data["id_transaksi"], data["id_produk"], data["jumlah"], data["harga_satuan"], subtotal))
        conn.commit()

        # Ambil baris terakhir
        cursor.execute("SELECT TOP 1 * FROM DetailTransaksi ORDER BY id_detail DESC")
        row = cursor.fetchone()
        cols = [c[0] for c in cursor.description]
        result = {cols[i]: row[i] for i in range(len(cols))}

        # Kurangi stok produk
        cursor.execute("UPDATE Produk SET stok = stok - ? WHERE id_produk = ?", 
                       (data["jumlah"], data["id_produk"]))
        conn.commit()

        # Tambah subtotal ke total transaksi
        cursor.execute("UPDATE Transaksi SET total_harga = total_harga + ? WHERE id_transaksi = ?",
                       (subtotal, data["id_transaksi"]))
        conn.commit()

    except Exception as e:
        conn.rollback()
        cursor.close()
        return jsonify({"error": "Gagal menambah detail transaksi", "detail": str(e)}), 500

    cursor.close()
    return jsonify(result), 201