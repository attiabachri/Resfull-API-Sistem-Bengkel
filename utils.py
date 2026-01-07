from functools import wraps
from flask import request, jsonify, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity
from collections import defaultdict
import time

# ======================================
# RATE LIMIT SETTINGS (global)
# ======================================
RATE_LIMIT = 30 # 30 request
WINDOW = 60 # per 60 detik
_rate_log = defaultdict(list)

# ======================================
# LOGIN COOLDOWN / DEBOUNCE
# ======================================
LOGIN_COOLDOWN = 10 # 10 detik
_last_login_request = defaultdict(float)

def login_cooldown():
    ip = request.remote_addr
    now = time.time()
    if now - _last_login_request[ip] < LOGIN_COOLDOWN:
        return jsonify({
            "error": "Sedang memproses login, jangan klik berkali-kali",
            "status": "ignored"
        }), 429
    _last_login_request[ip] = now
    return None

# ======================================
# Request Logger
# ======================================
def request_logger():
    print("===== REQUEST =====")
    print(f"IP: {request.remote_addr}")
    print(f"METHOD: {request.method}")
    print(f"URL: {request.url}")
    print("===================")
    return None

# ======================================
# Rate Limit Global
# ======================================
def rate_limit():
    ip = request.remote_addr
    now = time.time()
    
    # Bersihkan log request lama
    _rate_log[ip] = [t for t in _rate_log[ip] if now - t < WINDOW]
    
    # Cek apakah sudah melebihi limit
    if len(_rate_log[ip]) >= RATE_LIMIT:
        return jsonify({
            "error": f"Terlalu banyak request. Max {RATE_LIMIT} per {WINDOW} detik"
        }), 429
    
    _rate_log[ip].append(now)
    return None

# ======================================
# JWT Extract (tanpa error jika tidak ada)
# ======================================
def jwt_extract():
    try:
        verify_jwt_in_request()
        claims = get_jwt()
        g.user_id = claims.get("id_karyawan")
        g.user_role = claims.get("role")
        g.username = get_jwt_identity()
        print(f"✅ JWT Valid - User: {g.username}, Role: {g.user_role}")
    except Exception as e:
        print(f"⚠️ JWT Error: {str(e)}")
        g.user_id = None
        g.user_role = None
        g.username = None
    return None

# ======================================
# Require JSON (HANYA untuk POST/PUT/DELETE)
# ======================================
def require_json():
    # OPTIONS adalah preflight CORS → jangan divalidasi
    if request.method in ['GET', 'OPTIONS']:
        return None
    
    if not request.is_json:
        return jsonify({"error": "Request body harus JSON"}), 415
    return None

# ======================================
# Require Role Decorator
# ======================================
def require_role(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                verify_jwt_in_request()
                claims = get_jwt()
                user_role = claims.get("role")
                
                print(f"🔐 Checking role: {user_role} in {allowed_roles}")
                
                if user_role.lower() not in [r.lower() for r in allowed_roles]:
                    return jsonify({
                        "error": f"Akses ditolak. Role {user_role} tidak diizinkan"
                    }), 403
                
                return fn(*args, **kwargs)
            except Exception as e:
                return jsonify({"error": "Token tidak valid atau expired", "detail": str(e)}), 401
        return wrapper
    return decorator
