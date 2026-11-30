"""Kimlik doğrulama: bcrypt, imzalı JWT (httpOnly cookie), rol kontrolü, CSRF başlığı, hız sınırı."""
import time
import hashlib
import hmac
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from functools import wraps
from threading import Lock

import bcrypt
import jwt
from flask import current_app, g, request

from db import query
from utils import ApiError

CSRF_HEADER = "X-Requested-With"
CSRF_VALUE = "bumbunny"
_DUMMY_HASH = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt(12))


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(12)).decode("ascii")


def check_password(password: str, pw_hash: str | None) -> bool:
    """Kullanıcı yoksa da sahte hash ile karşılaştırır (zamanlama farkıyla kullanıcı tespitini engeller)."""
    target = pw_hash.encode("ascii") if pw_hash else _DUMMY_HASH
    try:
        ok = bcrypt.checkpw(password.encode("utf-8"), target)
    except ValueError:
        return False
    return ok and pw_hash is not None


def issue_token(user: dict) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["id"]),
        "role": user["role"],
        "pwd": hashlib.sha256(user["pw_hash"].encode()).hexdigest(),
        "iat": now,
        "exp": now + timedelta(hours=current_app.config["SESSION_HOURS"]),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def set_session_cookie(resp, token: str):
    resp.set_cookie(
        current_app.config["SESSION_COOKIE_NAME"],
        token,
        max_age=current_app.config["SESSION_HOURS"] * 3600,
        httponly=True,
        secure=current_app.config["COOKIE_SECURE"],
        samesite="Lax",
        path="/",
    )


def clear_session_cookie(resp):
    resp.delete_cookie(current_app.config["SESSION_COOKIE_NAME"], path="/", secure=current_app.config["COOKIE_SECURE"], httponly=True, samesite="Lax")


def current_admin():
    """Cookie'deki token geçerliyse ve kullanıcı hâlâ varsa admin kaydını döner, yoksa None."""
    if "admin" in g:
        return g.admin
    g.admin = None
    token = request.cookies.get(current_app.config["SESSION_COOKIE_NAME"])
    if token:
        try:
            data = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
            row = query(
                "SELECT id, username, role, pw_hash FROM admin_users WHERE id = %s", (int(data["sub"]),), one=True
            )
            if row and hmac.compare_digest(str(data.get("pwd", "")), hashlib.sha256(row.pop("pw_hash").encode()).hexdigest()):
                g.admin = row
        except (jwt.PyJWTError, ValueError, KeyError):
            g.admin = None
    return g.admin


def admin_required(role: str | None = None):
    """401: oturum yok · 403: yetkisiz rol veya CSRF başlığı eksik."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            admin = current_admin()
            if not admin:
                raise ApiError(401, "Please log in.")
            if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get(CSRF_HEADER) != CSRF_VALUE:
                raise ApiError(403, "Missing or invalid request header.")
            if role and admin["role"] != role:
                raise ApiError(403, "You are not allowed to do this.")
            return fn(*args, **kwargs)

        return wrapper

    return decorator


# ------------------------------------------------------------ basit hız sınırı (süreç içi)
_hits: dict[str, deque] = defaultdict(deque)
_lock = Lock()


def rate_limit(bucket: str, limit: int, window_seconds: int):
    ip = request.remote_addr or "unknown"
    key = f"{bucket}:{ip}"
    now = time.monotonic()
    with _lock:
        q = _hits[key]
        while q and now - q[0] > window_seconds:
            q.popleft()
        if len(q) >= limit:
            raise ApiError(429, "Too many attempts. Please wait a moment and try again.")
        q.append(now)
