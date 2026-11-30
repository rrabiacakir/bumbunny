"""Uygulama ayarları. Değerler ortam değişkenlerinden (veya backend/.env dosyasından) okunur."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
SCHEMA_FILE = ROOT_DIR / "database" / "schema.sql"


def _load_dotenv() -> None:
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


class Config:
    PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "")

    # MySQL
    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_USER = os.environ.get("DB_USER", "bumbunny")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "bumbunny")
    DB_NAME = os.environ.get("DB_NAME", "bumbunny")

    # Oturum (imzalı JWT, httpOnly cookie)
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    SESSION_COOKIE_NAME = "bb_session"
    SESSION_HOURS = int(os.environ.get("SESSION_HOURS", "8"))
    COOKIE_SECURE = _bool("COOKIE_SECURE", False)  # HTTPS arkasında True yapın

    # Yüklemeler
    UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", str(BASE_DIR / "uploads")))
    MAX_CONTENT_LENGTH = 12 * 1024 * 1024  # 12 MB

    # SMTP is optional; notification is skipped when it is not configured.
    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    MAIL_FROM = os.environ.get("MAIL_FROM", "Bum Bunny <hello@bumbunny.example>")
    STAFF_EMAIL = os.environ.get("STAFF_EMAIL", "")
    EVENT_PRIVACY_URL = os.environ.get("EVENT_PRIVACY_URL", "")

    # İlk yönetici (manage.py setup)
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

    DEMO_MODE = _bool("DEMO_MODE", True)
    DEBUG = _bool("FLASK_DEBUG", False)
    JSON_SORT_KEYS = False
