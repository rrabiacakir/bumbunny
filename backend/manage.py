"""Yönetim komutları.

  python manage.py init-db [--drop]      Veritabanı + tabloları oluşturur
  python manage.py seed [--force]        Örnek menü, galeri ve kampanya verisi
  python manage.py create-admin USER [--role OWNER|STAFF]   (parola sorulur veya ADMIN_PASSWORD)
  python manage.py setup                 init-db + seed + ADMIN_USERNAME/ADMIN_PASSWORD ile yönetici
"""
import argparse
import getpass
import os
import re
import sys

import pymysql

from app import create_app
from config import SCHEMA_FILE
from db import connect
from security import hash_password


def _statements(path):
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if not l.strip().startswith("--")]
    for stmt in "\n".join(lines).split(";\n"):
        stmt = stmt.strip().rstrip(";")
        if stmt and not re.match(r"(?i)^(CREATE DATABASE|USE)\b", stmt):
            yield stmt


def init_db(app, drop=False):
    name = app.config["DB_NAME"]
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        sys.exit("DB_NAME yalnızca harf, rakam ve alt çizgi içerebilir.")
    with app.app_context():
        conn = connect(database=False)
        with conn.cursor() as cur:
            if drop:
                cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        conn.close()
        conn = connect()
        with conn.cursor() as cur:
            for stmt in _statements(SCHEMA_FILE):
                cur.execute(stmt)
            # V3 upgrade: preserve all existing requests, products and accounts.
            cur.execute("SELECT COUNT(*) AS n FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=%s AND TABLE_NAME='event_requests' AND COLUMN_NAME='purpose'", (name,))
            if not cur.fetchone()["n"]:
                cur.execute("ALTER TABLE event_requests ADD COLUMN purpose VARCHAR(120) NULL AFTER phone")
        conn.commit()
        conn.close()
    print(f"✔ Veritabanı hazır: {name}")


def seed(app, force=False):
    import seed_data as sd
    with app.app_context():
        conn = connect()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) AS n FROM categories")
        if cur.fetchone()["n"] and not force:
            print("• Menü zaten dolu; --force ile yeniden yüklenir (mevcut menü silinir).")
            conn.close()
            return
        if force:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0")
            for t in ("campaign_products", "campaigns", "product_tags", "product_images", "product_variants",
                      "products", "tags", "categories", "gallery_images"):
                cur.execute(f"TRUNCATE TABLE {t}")
            cur.execute("SET FOREIGN_KEY_CHECKS = 1")
        cats, tags, prods = {}, {}, {}
        for name, slug, order in sd.CATEGORIES:
            cur.execute("INSERT INTO categories (name, slug, sort_order) VALUES (%s,%s,%s)", (name, slug, order))
            cats[slug] = cur.lastrowid
        for name, typ in sd.TAGS:
            cur.execute("INSERT INTO tags (name, type) VALUES (%s,%s)", (name, typ))
            tags[name] = cur.lastrowid
        for slug, name, desc, origin, daily, variants, tag_names in sd.PRODUCTS:
            cur.execute("INSERT INTO products (category_id, name, description, origin, is_daily) VALUES (%s,%s,%s,%s,%s)",
                        (cats[slug], name, desc, origin, daily))
            pid = prods[name] = cur.lastrowid
            for label, price in variants:
                cur.execute("INSERT INTO product_variants (product_id, label, price) VALUES (%s,%s,%s)", (pid, label, price))
            for t in tag_names:
                cur.execute("INSERT INTO product_tags (product_id, tag_id) VALUES (%s,%s)", (pid, tags[t]))
        for i, (url, caption) in enumerate(sd.GALLERY):
            cur.execute("INSERT INTO gallery_images (url, caption, sort_order) VALUES (%s,%s,%s)", (url, caption, (i + 1) * 10))
        c = sd.CAMPAIGN
        cur.execute("INSERT INTO campaigns (title, description, max_price) VALUES (%s,%s,%s)", (c["title"], c["description"], c["max_price"]))
        cid = cur.lastrowid
        for role, names in (("DESSERT", c["desserts"]), ("DRINK", c["drinks"])):
            for n in names:
                cur.execute("INSERT INTO campaign_products (campaign_id, product_id, role) VALUES (%s,%s,%s)", (cid, prods[n], role))
        cur.execute("UPDATE site_meta SET v = v + 1 WHERE k = 'menu'")
        conn.commit()
        conn.close()
    print(f"✔ Örnek veri yüklendi: {len(sd.PRODUCTS)} ürün, {len(sd.CATEGORIES)} kategori")


def create_admin(app, username, role, password=None):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,40}", username):
        sys.exit("Kullanıcı adı 3-40 karakter olmalı (harf, rakam, . _ -).")
    password = password or os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Parola (en az 10 karakter): ")
    if len(password) < 10 or len(password.encode("utf-8")) > 72:
        sys.exit("Password must be at least 10 characters and at most 72 UTF-8 bytes.")
    with app.app_context():
        conn = connect()
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO admin_users (username, pw_hash, role) VALUES (%s,%s,%s) "
                "ON DUPLICATE KEY UPDATE pw_hash = VALUES(pw_hash), role = VALUES(role)",
                (username, hash_password(password), role))
        conn.commit()
        conn.close()
    print(f"✔ Yönetici hazır: {username} ({role})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init-db"); p.add_argument("--drop", action="store_true")
    p = sub.add_parser("seed"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("create-admin"); p.add_argument("username"); p.add_argument("--role", choices=["OWNER", "STAFF"], default="OWNER")
    sub.add_parser("setup")
    args = ap.parse_args()
    app = create_app()
    try:
        if args.cmd == "init-db":
            init_db(app, args.drop)
        elif args.cmd == "seed":
            seed(app, args.force)
        elif args.cmd == "create-admin":
            create_admin(app, args.username, args.role)
        elif args.cmd == "setup":
            init_db(app); seed(app)
            create_admin(app, app.config["ADMIN_USERNAME"], "OWNER", app.config["ADMIN_PASSWORD"] or None)
    except pymysql.MySQLError as e:
        sys.exit(f"MySQL hatası: {e}\nDB_* ayarlarını (backend/.env) ve MySQL'in çalıştığını kontrol edin.")


if __name__ == "__main__":
    main()
