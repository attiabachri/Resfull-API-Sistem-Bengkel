from flask import Blueprint, jsonify, request
from config import conn
from utils import require_role, jwt_extract, rate_limit, request_logger

laporan_bp = Blueprint("laporan", __name__, url_prefix="/laporan")

@laporan_bp.before_request
def laporan_middleware():
    request_logger()
    jwt_extract()
    resp = rate_limit()
    if resp: return resp


# =======================
# 1. LAPORAN PENJUALAN
# =======================
@laporan_bp.get("/penjualan")
@require_role("owner", "admin")
def laporan_penjualan():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            CONVERT(date, tanggal_transaksi) AS tanggal,
            SUM(total_harga) AS total_penjualan,
            COUNT(*) AS jumlah_transaksi
        FROM Transaksi
        WHERE is_deleted = 0
        GROUP BY CONVERT(date, tanggal_transaksi)
        ORDER BY tanggal DESC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    result = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(result), 200


# =======================
# 2. LAPORAN PEMBELIAN
# =======================
@laporan_bp.get("/pembelian")
@require_role("owner", "admin")
def laporan_pembelian():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            CONVERT(date, tanggal_pembelian) AS tanggal,
            SUM(total_biaya) AS total_pembelian,
            COUNT(*) AS jumlah_pembelian
        FROM Pembelian
        GROUP BY CONVERT(date, tanggal_pembelian)
        ORDER BY tanggal DESC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    result = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(result), 200


# =======================
# 3. LAPORAN STOK MINIM
# =======================
@laporan_bp.get("/stok")
@require_role("owner", "admin")
def laporan_stok():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            id_produk, nama_produk, stok, merek
        FROM Produk
        WHERE stok < 10 AND is_deleted = 0
        ORDER BY stok ASC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    result = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(result), 200


# =======================
# 4. GRAFIK PENDAPATAN
# =======================
@laporan_bp.get("/pendapatan")
@require_role("owner", "admin")
def grafik_pendapatan():
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            CONVERT(date, tanggal_transaksi) AS tanggal,
            SUM(total_harga) AS pendapatan
        FROM Transaksi
        WHERE is_deleted = 0
        GROUP BY CONVERT(date, tanggal_transaksi)
        ORDER BY tanggal ASC
    """)
    rows = cursor.fetchall()
    cols = [c[0] for c in cursor.description]
    result = [{cols[i]: r[i] for i in range(len(cols))} for r in rows]
    cursor.close()
    return jsonify(result), 200
