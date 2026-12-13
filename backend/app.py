"""Bum Bunny · Flask uygulaması. Hem REST API'yi hem de statik frontend'i sunar."""
import logging
from html import escape
from urllib.parse import urlsplit

import pymysql
from flask import Flask, abort, jsonify, redirect, request, send_from_directory, make_response
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from config import FRONTEND_DIR, Config
from db import close_db, query
from security import current_admin
from site_settings import render_copy
from utils import ApiError

CSP = (
    "default-src 'self'; img-src 'self' data: https:; style-src 'self' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; script-src 'self'; frame-src https://www.google.com https://maps.google.com; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_object)
    if not app.config.get("SECRET_KEY") or len(app.config["SECRET_KEY"].encode("utf-8")) < 32:
        raise RuntimeError("Set SECRET_KEY to a random value of at least 32 bytes in backend/.env.")
    base = app.config.get("PUBLIC_BASE_URL", "").rstrip("/")
    if base:
        u = urlsplit(base)
        if u.scheme != "https" or not u.hostname or u.username or u.password or u.path or u.query or u.fragment:
            raise RuntimeError("PUBLIC_BASE_URL must be an HTTPS origin without a path.")
    app.json.sort_keys = False
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    from routes import admin, auth, campaigns, categories, events, gallery, products, settings
    for module in (auth, products, categories, events, gallery, campaigns, admin, settings):
        app.register_blueprint(module.bp)

    app.teardown_appcontext(close_db)

    # ------------------------------------------------------------ hata cevapları
    @app.errorhandler(ApiError)
    def api_error(e):
        body = {"error": e.message}
        if e.details:
            body["details"] = e.details
        return jsonify(body), e.status

    @app.errorhandler(pymysql.err.OperationalError)
    @app.errorhandler(pymysql.err.InterfaceError)
    def db_down(e):
        app.logger.error("Veritabanı hatası: %s", e)
        return jsonify({"error": "Service temporarily unavailable. Please try again shortly."}), 503

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_e):
        return jsonify({"error": "The file is too large (max 12 MB)."}), 413

    @app.errorhandler(HTTPException)
    def http_error(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": e.description or e.name}), e.code
        return e

    @app.errorhandler(Exception)
    def unexpected(e):
        app.logger.exception("Beklenmeyen hata")
        if request.path.startswith("/api/"):
            return jsonify({"error": "Something went wrong on our side."}), 500
        return "Something went wrong.", 500

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Content-Security-Policy", CSP)
        if request.path.startswith(("/api/auth", "/admin", "/api/dashboard", "/api/audit-logs", "/api/events", "/api/menu-qr", "/api/bulk-prices")) or request.method not in ("GET", "HEAD", "OPTIONS"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    # ------------------------------------------------------------ sayfalar
    def page(folder, name):
        directory = FRONTEND_DIR / folder if folder else FRONTEND_DIR
        if not folder and name.endswith(".html"):
            html = (directory / name).read_text(encoding="utf-8")
            if name != "privacy.html":
                try:
                    html = render_copy(html, name, settings.get_settings()["site_copy"])
                except (pymysql.MySQLError, ValueError, TypeError):
                    app.logger.warning("Site content unavailable; using defaults.")
            if app.config["DEMO_MODE"]:
                html = html.replace('<body>', '<body><div class="demo-notice" role="status">DEMO · Menu transcribed from a supplied photo; availability and campaign terms need confirmation.</div>', 1)
                html = html.replace('</head>', '<meta name="robots" content="noindex,nofollow"></head>', 1)
            elif base:
                canonical = base + request.path
                html = html.replace('content="/img/', f'content="{escape(base)}/img/')
                html = html.replace('</head>', f'<link rel="canonical" href="{escape(canonical)}"><meta property="og:url" content="{escape(canonical)}"><meta property="og:locale" content="tr_TR"><meta property="og:site_name" content="Bum Bunny Coffee"><meta name="twitter:card" content="summary_large_image"></head>', 1)
            # Version shared assets to avoid old cached JavaScript after deployments.
            html = html.replace('/js/core.js"', '/js/core.js?v=20261214-copy"').replace('/css/styles.css"', '/css/styles.css?v=20261214-copy"').replace('/js/menu.js"', '/js/menu.js?v=20261214-copy"').replace('/js/location.js"', '/js/location.js?v=20261214-copy"')
            response = make_response(html)
            response.headers["Cache-Control"] = "no-cache"
            return response
        return send_from_directory(directory, name)

    @app.get("/")
    def home():
        return page("", "index.html")

    @app.get("/menu")
    @app.get("/menu/<slug>")
    def menu(slug=None):
        return page("", "menu.html")

    @app.get("/venue")
    def venue():
        return page("", "venue.html")

    @app.get("/organizasyon")
    def organization():
        return page("", "events.html")

    @app.get("/aydinlatma-metni")
    def privacy_notice():
        return page("", "privacy.html")

    @app.get("/location")
    def location():
        return page("", "location.html")

    @app.get("/admin/login")
    def admin_login():
        if current_admin():
            return redirect("/admin")
        return page("admin", "login.html")

    @app.get("/admin")
    def admin_home():  # sunumdaki proxy.ts: oturum yoksa /admin açılmaz
        if not current_admin():
            return redirect("/admin/login")
        return page("admin", "index.html")

    # ------------------------------------------------------------ statik dosyalar
    for folder in ("css", "js", "img"):
        app.add_url_rule(
            f"/{folder}/<path:filename>", f"static_{folder}",
            lambda filename, folder=folder: send_from_directory(FRONTEND_DIR / folder, filename, max_age=3600 if not app.config["DEBUG"] else 0),
        )

    @app.get("/uploads/<path:filename>")
    def uploads(filename):
        return send_from_directory(app.config["UPLOAD_DIR"], filename, max_age=86400)

    @app.get("/favicon.svg")
    def favicon():
        return page("img", "favicon.svg")

    @app.get("/robots.txt")
    def robots():
        if app.config["DEMO_MODE"] or not base:
            return app.response_class("User-agent: *\nDisallow: /\n", mimetype="text/plain")
        return app.response_class(f"User-agent: *\nDisallow: /admin\nDisallow: /api/\nSitemap: {base}/sitemap.xml\n", mimetype="text/plain")

    @app.get("/sitemap.xml")
    def sitemap():
        if app.config["DEMO_MODE"] or not base:
            abort(404)
        urls = "".join(f"<url><loc>{escape(base)}{p}</loc></url>" for p in ("/", "/menu", "/venue", "/organizasyon", "/location"))
        return app.response_class(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', mimetype="application/xml")

    @app.get("/api/health")
    def health():
        query("SELECT 1 AS ok", one=True)
        return jsonify({"status": "ok", "database": True})

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=Config.DEBUG)
