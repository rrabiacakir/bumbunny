"""Generate a localhost-only demo configuration without storing an admin password."""
from getpass import getpass
from pathlib import Path
import secrets

path = Path(__file__).resolve().parent / ".env"
if path.exists():
    raise SystemExit(".env already exists; it was not overwritten. Edit it manually if needed.")
password = getpass("MySQL password for bumbunny_v3 (from Workbench): ")
if not password or any(c in password for c in '\r\n') or password != password.strip().strip('"').strip("'"):
    raise SystemExit("Use a non-empty password without leading/trailing whitespace or quotes.")
values = {"DB_HOST":"127.0.0.1", "DB_PORT":"3306", "DB_USER":"bumbunny_v3", "DB_PASSWORD":password,
          "DB_NAME":"bumbunny_v3", "SECRET_KEY":secrets.token_hex(32), "COOKIE_SECURE":"false", "DEMO_MODE":"true",
          "ADMIN_USERNAME":"admin", "ADMIN_PASSWORD":"", "PUBLIC_BASE_URL":"", "EVENT_PRIVACY_URL":""}
with path.open("x", encoding="utf-8") as f:
    f.write("\n".join(f"{k}={v}" for k,v in values.items()) + "\n")
print("Local configuration created. Run manage.py setup next; it will ask for the admin password.")
