"""MySQL bağlantı yardımcıları (PyMySQL). Her istek kendi bağlantısını açar ve kapatır."""
from contextlib import contextmanager

import pymysql
from flask import current_app, g
from pymysql.cursors import DictCursor


def connect(database: bool = True, **overrides):
    cfg = current_app.config if current_app else None
    return pymysql.connect(
        host=overrides.get("host", cfg["DB_HOST"]),
        port=overrides.get("port", cfg["DB_PORT"]),
        user=overrides.get("user", cfg["DB_USER"]),
        password=overrides.get("password", cfg["DB_PASSWORD"]),
        database=cfg["DB_NAME"] if database else None,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
        connect_timeout=5,
    )


def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        try:
            db.close()
        except pymysql.MySQLError:
            pass


def query(sql, args=None, one=False):
    """SELECT çalıştırır. Parametreler her zaman %s ile bağlanır (SQL injection'a karşı)."""
    with get_db().cursor() as cur:
        cur.execute(sql, args or ())
        return cur.fetchone() if one else cur.fetchall()


def execute(sql, args=None):
    """INSERT/UPDATE/DELETE. (lastrowid, rowcount) döner. Commit `transaction()` ile yapılır."""
    with get_db().cursor() as cur:
        cur.execute(sql, args or ())
        return cur.lastrowid, cur.rowcount


@contextmanager
def transaction():
    db = get_db()
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
