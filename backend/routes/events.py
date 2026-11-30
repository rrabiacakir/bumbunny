from datetime import datetime

from flask import Blueprint, current_app, jsonify, request

import mailer
from db import execute, query, transaction
from security import admin_required, current_admin, rate_limit
from utils import ApiError, audit
from validators import Validator
from routes.settings import get_settings
from zoneinfo import ZoneInfo
from event_policy import collection_policy

bp = Blueprint("events", __name__, url_prefix="/api")

COLUMNS = "id, contact_name, email, phone, purpose, party_size, event_date, message, status, handled_by, created_at"


def _out(row):
    row = dict(row)
    for k in ("event_date", "created_at"):
        row[k] = row[k].strftime("%Y-%m-%dT%H:%M")
    return row


@bp.get("/events/availability")
def availability():
    return jsonify(collection_policy(current_app.config, get_settings()))


@bp.post("/events")
def create_event():
    if not collection_policy(current_app.config, get_settings())["enabled"]:
        raise ApiError(403, "Event requests are currently disabled.")
    rate_limit("events", limit=5, window_seconds=600)
    payload = request.get_json(silent=True)
    # Reject automated submissions that fill the hidden honeypot.
    if isinstance(payload, dict) and payload.get("website"):
        raise ApiError(422, "Invalid submission.")
    v = Validator(payload)
    v.string("contact_name", 80, min_len=2).string("purpose", 120, min_len=2).email("email").phone("phone")
    v.integer("party_size", 1, 200).datetime("event_date").string("message", 500, required=False)
    d = v.done()
    if len("".join(c for c in d["phone"] if c.isdigit())) < 7:
        raise ApiError(422, "Invalid phone number.", {"phone": "Geçerli bir telefon girin."})
    if d["event_date"] <= datetime.now(ZoneInfo("Europe/Istanbul")).replace(tzinfo=None):
        raise ApiError(422, "Please check the highlighted fields.", {"event_date": "Pick a date in the future."})
    with transaction():
        eid, _ = execute(
            "INSERT INTO event_requests (contact_name, email, phone, purpose, party_size, event_date, message) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (d["contact_name"], d["email"], d["phone"], d["purpose"], d["party_size"], d["event_date"], d["message"]))
    # The database is the source of truth. Optional staff email contains no guest details.
    cfg = current_app.config
    if not cfg["DEMO_MODE"] and cfg["SMTP_HOST"] and cfg["STAFF_EMAIL"]:
        mailer.send_mail(cfg, cfg["STAFF_EMAIL"], "Yeni organizasyon talebi", ["Yeni bir organizasyon talebi alındı. Yönetim panelinden inceleyin."])
    return jsonify({"ok": True, "id": eid}), 201


@bp.get("/events")
@admin_required()
def list_events():
    status = request.args.get("status")
    if status and status not in ("PENDING", "APPROVED", "REJECTED"):
        raise ApiError(422, "Unknown status.")
    sql = f"SELECT {COLUMNS} FROM event_requests"
    rows = query(sql + (" WHERE status = %s" if status else "") + " ORDER BY status = 'PENDING' DESC, event_date", (status,) if status else ())
    return jsonify([_out(r) for r in rows])


@bp.patch("/events/<int:event_id>")
@admin_required()
def update_event(event_id):
    d = Validator(request.get_json(silent=True)).enum("status", ("PENDING", "APPROVED", "REJECTED")).done()
    admin = current_admin()
    with transaction():
        ev = query(f"SELECT {COLUMNS} FROM event_requests WHERE id = %s FOR UPDATE", (event_id,), one=True)
        if not ev:
            raise ApiError(404, "Event request not found.")
        execute("UPDATE event_requests SET status = %s, handled_by = %s WHERE id = %s", (d["status"], admin["id"], event_id))
        audit(admin, "UPDATE", "event_request", event_id, f"{ev['status']} → {d['status']}")
    ev = query(f"SELECT {COLUMNS} FROM event_requests WHERE id = %s", (event_id,), one=True)
    return jsonify(_out(ev))
