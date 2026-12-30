"""Sprint 5 — authentification, rôles et sessions Redis."""
import hashlib
import os
import secrets
from datetime import datetime, timezone
from functools import wraps

from flask import Blueprint, jsonify, redirect, render_template, request

from services import mongo_client, redis_client

bp = Blueprint("auth", __name__)
SESSION_TTL = int(os.getenv("SESSION_TTL", "3600"))
ROLES = ("admin", "analyste", "metier")


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000).hex()
    return f"{salt}${digest}"


def check_password(password, stored):
    try:
        salt, digest = stored.split("$", 1)
    except (ValueError, AttributeError):
        return False
    return secrets.compare_digest(hash_password(password, salt).split("$", 1)[1], digest)


def create_session(username, role):
    token = secrets.token_urlsafe(32)
    redis_client.get_client().setex(
        f"session:{token}", SESSION_TTL, f"{username}|{role}")
    return token


def current_user():
    header = request.headers.get("Authorization", "")
    token = header[7:] if header.startswith("Bearer ") else request.cookies.get("elk_token")
    if not token:
        return None
    raw = redis_client.get_client().get(f"session:{token}")
    if not raw:
        return None
    username, role = raw.split("|", 1)
    return {"username": username, "role": role, "token": token}


def require_role(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                return jsonify({"error": "Non authentifié"}), 401
            if roles and user["role"] not in roles:
                return jsonify({"error": "Rôle insuffisant"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


@bp.get("/login")
def login_page():
    return render_template("login.html")


@bp.post("/api/v1/register")
def register():
    data = request.get_json(silent=True) or {}
    username, password, role = data.get("username"), data.get("password"), data.get("role", "analyste")
    if not username or not password:
        return jsonify({"error": "username et password requis"}), 400
    if role not in ROLES:
        return jsonify({"error": "rôle invalide"}), 400
    db = mongo_client.get_db()
    if db.users.find_one({"username": username}):
        return jsonify({"error": "utilisateur existe déjà"}), 409
    db.users.insert_one({"username": username, "password": hash_password(password),
                         "role": role, "created_at": datetime.now(timezone.utc)})
    return jsonify({"username": username, "role": role}), 201


@bp.post("/api/v1/login")
def login():
    data = request.get_json(silent=True) or {}
    user = mongo_client.get_db().users.find_one({"username": data.get("username")})
    if not user or not check_password(data.get("password", ""), user.get("password", "")):
        return jsonify({"error": "Identifiants invalides"}), 401
    token = create_session(user["username"], user["role"])
    response = jsonify({"token": token, "role": user["role"], "username": user["username"]})
    response.set_cookie("elk_token", token, httponly=True, max_age=SESSION_TTL)
    return response


@bp.post("/api/v1/logout")
def logout():
    user = current_user()
    if user:
        redis_client.get_client().delete(f"session:{user['token']}")
    response = jsonify({"status": "logged out"})
    response.delete_cookie("elk_token")
    return response


@bp.get("/api/v1/me")
def me():
    user = current_user()
    return jsonify(user or {"error": "Non authentifié"}), 200 if user else 401
