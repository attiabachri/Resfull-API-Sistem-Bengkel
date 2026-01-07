from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from config import conn
import pyodbc
from utils import request_logger, rate_limit, login_cooldown

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")  # <-- FIX DI SINI


# ======================
# REGISTER USER
# ======================
@auth_bp.post("/register")
def register():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body JSON kosong"}), 400

    username = data.get("username")
    password = data.get("password")
    nama = data.get("nama")
    role = data.get("role", "Kasir")

    if not username or not password:
        return jsonify({"error": "username & password wajib diisi"}), 400

    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO Karyawan (username, password_hash, nama, role)
            OUTPUT INSERTED.id_karyawan, INSERTED.username, INSERTED.role
            VALUES (?, ?, ?, ?)
        """, (username, password, nama, role))
        result = cursor.fetchone()
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "Gagal register", "detail": str(e)}), 500
    finally:
        cursor.close()

    return jsonify({
        "id_karyawan": result[0],
        "username": result[1],
        "role": result[2],
        "msg": "Registrasi berhasil"
    }), 201


# ======================
# LOGIN USER
# ======================
@auth_bp.post("/login")
def login():
    # Log request & global rate limiter
    if (res := request_logger()): return res
    if (res := rate_limit()): return res

    # Debounce / cooldown CLICK LOGIN
    if (res := login_cooldown()): return res

    if not request.is_json:
        return jsonify({"error": "Request harus JSON"}), 415

    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    cursor = conn.cursor()
    cursor.execute("""
        SELECT id_karyawan, password_hash, role
        FROM Karyawan WHERE username=? AND is_deleted=0
    """, (username,))
    user = cursor.fetchone()
    cursor.close()

    if not user:
        return jsonify({"error": "Username tidak ditemukan"}), 404

    if password != user[1]:
        return jsonify({"error": "Password salah"}), 401

    token = create_access_token(
        identity=username,
        additional_claims={
            "id_karyawan": user[0],
            "role": user[2]
        }
    )

    return jsonify({
        "msg": f"Selamat datang {username}",
        "role": user[2],
        "token": token
    }), 200
