"""Ortak yardımcılar: hata sınıfı, JSON cevabı, slug, audit log, menü önbelleği."""
import re
import unicodedata

import pymysql
from flask import jsonify, request

from db import execute, query


class ApiError(Exception):
    def __init__(self, status: int, message: str, details: dict | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.details = details or {}


def json_response(data, status: int = 200, cache_state: str | None = None):
    """JSON döner; GET isteklerinde ETag ile koşullu istek (304) destekler."""
    resp = jsonify(data)
    resp.status_code = status
    resp.headers["Cache-Control"] = "no-cache"
    if cache_state:
        resp.headers["X-Cache"] = cache_state
    if request.method == "GET" and status == 200:
        resp.add_etag()
        resp.make_conditional(request)
    return resp


_TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.translate(_TR)).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "item"


def audit(admin, action: str, entity: str, entity_id: int | None = None, details: str | None = None):
    """Her yönetici değişikliği, değişikliğin kendisiyle aynı transaction içinde kaydedilir."""
    execute(
        "INSERT INTO audit_logs (admin_id, action, entity, entity_id, details) VALUES (%s,%s,%s,%s,%s)",
        (admin["id"] if admin else None, action, entity, entity_id, (details or "")[:500] or None),
    )


# ------------------------------------------------------------ menü önbelleği
# Sunumdaki "revalidateTag('menu')" karşılığı: site_meta.menu sürümü her yazmada artar.
_store: dict = {}


def bump_menu_version():
    execute("UPDATE site_meta SET v = v + 1 WHERE k = 'menu'")


def cached(key, builder):
    """(veri, 'HIT'|'MISS'|'STALE') döner. Veritabanı kapalıysa son iyi veri (STALE) verilir, yoksa 503."""
    try:
        row = query("SELECT v FROM site_meta WHERE k = 'menu'", one=True)
        version = row["v"] if row else 0
        entry = _store.get(key)
        if entry and entry["ver"] == version:
            return entry["data"], "HIT"
        data = builder()
        _store[key] = {"ver": version, "data": data}
        return data, "MISS"
    except (pymysql.err.OperationalError, pymysql.err.InterfaceError):
        entry = _store.get(key)
        if entry:
            return entry["data"], "STALE"
        raise ApiError(503, "Service temporarily unavailable. Please try again shortly.")
