from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import JWT_SECRET_KEY, JWT_EXPIRES

# Import semua blueprint
from routes.auth import auth_bp
from routes.karyawan import karyawan_bp
from routes.produk import produk_bp
from routes.pelanggan import pelanggan_bp
from routes.kendaraan import kendaraan_bp
from routes.servis import servis_bp
from routes.pembelian import pembelian_bp
from routes.detail_pembelian import detail_pembelian_bp
from routes.transaksi import transaksi_bp
from routes.detail_transaksi import detail_transaksi_bp
from routes.laporan_owner import laporan_bp

# INIT APP
app = Flask(__name__)

# KONFIGURASI CORS - jika frontend React, ubah origin sesuai URL Anda
CORS(app, resources={r"/*": {"origins": "*"}})



# JWT CONFIG
app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = JWT_EXPIRES
jwt = JWTManager(app)

# REGISTER SEMUA BLUEPRINT
# (urutannya benar, auth harus paling atas)
app.register_blueprint(auth_bp)
app.register_blueprint(karyawan_bp)
app.register_blueprint(produk_bp)
app.register_blueprint(pelanggan_bp)
app.register_blueprint(kendaraan_bp)
app.register_blueprint(servis_bp)
app.register_blueprint(pembelian_bp)
app.register_blueprint(detail_pembelian_bp)
app.register_blueprint(transaksi_bp)
app.register_blueprint(detail_transaksi_bp)
app.register_blueprint(laporan_bp)

if __name__ == "__main__":
    app.run(debug=True)
