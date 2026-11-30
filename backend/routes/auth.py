from flask import Blueprint, current_app, jsonify, request

from db import execute, query, transaction
from security import (
    admin_required, check_password, clear_session_cookie, current_admin, hash_password,
    issue_token, rate_limit, set_session_cookie,
)
from utils import ApiError, audit
from validators import Validator

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/login")
def login():
    if request.headers.get("X-Requested-With") != "bumbunny":
        raise ApiError(403, "Missing or invalid request header.")
    rate_limit("login", limit=5, window_seconds=60)  # parola tahminine karşı
    data = request.get_json(silent=True)
    v = Validator(data).string("username", 40).password("password").done()
    user = query("SELECT id, username, role, pw_hash FROM admin_users WHERE username = %s", (v["username"],), one=True)
    if not check_password(v["password"], user["pw_hash"] if user else None):
        raise ApiError(401, "Wrong username or password.")
    resp = jsonify({"id": user["id"], "username": user["username"], "role": user["role"]})
    set_session_cookie(resp, issue_token(user))
    return resp


@bp.post("/logout")
def logout():
    if request.headers.get("X-Requested-With") != "bumbunny":
        raise ApiError(403, "Missing or invalid request header.")
    resp = jsonify({"ok": True})
    clear_session_cookie(resp)
    return resp


@bp.get("/me")
def me():
    admin = current_admin()
    if not admin:
        raise ApiError(401, "Please log in.")
    return jsonify(admin)


@bp.post("/password")
@admin_required()
def change_password():
    admin = current_admin()
    v = Validator(request.get_json(silent=True)).password("current_password").password("new_password", minimum=10).done()
    row = query("SELECT pw_hash FROM admin_users WHERE id = %s", (admin["id"],), one=True)
    if not check_password(v["current_password"], row["pw_hash"]):
        raise ApiError(422, "Current password is incorrect.", {"current_password": "Current password is incorrect."})
    with transaction():
        execute("UPDATE admin_users SET pw_hash = %s WHERE id = %s", (hash_password(v["new_password"]), admin["id"]))
        audit(admin, "UPDATE", "admin_user", admin["id"], "password changed")
    resp = jsonify({"ok": True})
    clear_session_cookie(resp)
    return resp
