from flask import Blueprint, jsonify, request

from db import execute, query, transaction
from security import admin_required, current_admin
from utils import ApiError, audit, bump_menu_version, json_response
from validators import Validator

bp = Blueprint("campaigns", __name__, url_prefix="/api")


def _build(only_active: bool):
    rows = query("SELECT id, title, description, max_price, starts_at, is_active FROM campaigns"
                 + (" WHERE is_active = 1 AND starts_at <= NOW()" if only_active else "") + " ORDER BY id DESC")
    if not rows:
        return []
    ids = [r["id"] for r in rows]
    items = query(
        "SELECT cp.campaign_id, cp.role, p.id AS product_id, p.name, p.is_available FROM campaign_products cp "
        "JOIN products p ON p.id = cp.product_id WHERE cp.campaign_id IN (%s) ORDER BY p.name" % ",".join(["%s"] * len(ids)), ids)
    out = []
    for r in rows:
        mine = [i for i in items if i["campaign_id"] == r["id"]]
        out.append({
            "id": r["id"], "title": r["title"], "description": r["description"],
            "max_price": float(r["max_price"]), "starts_at": r["starts_at"].strftime("%Y-%m-%dT%H:%M"),
            "is_active": bool(r["is_active"]),
            "products": [{"product_id": i["product_id"], "name": i["name"], "role": i["role"], "is_available": bool(i["is_available"])} for i in mine],
        })
    return out


@bp.get("/campaigns")
def list_campaigns():
    if request.args.get("all") == "1":
        if not current_admin():
            raise ApiError(401, "Please log in.")
        return jsonify(_build(False))
    # Başlangıç saati zamana bağlı olduğu için sürüm-önbelleğine alınmaz (sorgu hafif).
    return json_response(_build(True))


def _parse(payload, partial):
    v = Validator(payload, partial)
    if not isinstance(payload, dict):
        return v.done()
    v.string("title", 80).string("description", 300, required=False).decimal("max_price").boolean("is_active", True)
    v.datetime("starts_at", required=False)
    if "products" in (payload or {}) or not partial:
        raw = (payload or {}).get("products")
        clean = []
        if not isinstance(raw, list) or not (len(raw) == 0 or 2 <= len(raw) <= 150):
            v.errors["products"] = "Pick at least one dessert and one drink, or leave both empty if eligibility is not confirmed."
        else:
            seen = set()
            for item in raw:
                if not (isinstance(item, dict) and isinstance(item.get("product_id"), int) and item.get("role") in ("DESSERT", "DRINK")):
                    v.errors["products"] = "Invalid product list."
                    break
                if item["product_id"] not in seen:
                    seen.add(item["product_id"]); clean.append({"product_id": item["product_id"], "role": item["role"]})
            roles = {c["role"] for c in clean}
            if "products" not in v.errors and clean and roles != {"DESSERT", "DRINK"}:
                v.errors["products"] = "Pick at least one dessert and one drink, or leave both empty if eligibility is not confirmed."
        v.out["products"] = clean
    return v.done()


def _save_products(cid, products):
    execute("DELETE FROM campaign_products WHERE campaign_id = %s", (cid,))
    ids = [p["product_id"] for p in products]
    if not ids:
        return
    found = {r["id"] for r in query("SELECT id FROM products WHERE id IN (%s)" % ",".join(["%s"] * len(ids)), ids)}
    if len(found) != len(ids):
        raise ApiError(422, "Unknown product in the list.", {"products": "One of the products no longer exists."})
    for p in products:
        execute("INSERT INTO campaign_products (campaign_id, product_id, role) VALUES (%s,%s,%s)", (cid, p["product_id"], p["role"]))


@bp.post("/campaigns")
@admin_required()
def create_campaign():
    d = _parse(request.get_json(silent=True), False)
    admin = current_admin()
    with transaction():
        cid, _ = execute("INSERT INTO campaigns (title, description, max_price, starts_at, is_active) VALUES (%s,%s,%s,COALESCE(%s, NOW()),%s)",
                         (d["title"], d["description"], d["max_price"], d.get("starts_at"), d["is_active"]))
        _save_products(cid, d["products"])
        audit(admin, "CREATE", "campaign", cid, d["title"])
        bump_menu_version()
    return jsonify(next(c for c in _build(False) if c["id"] == cid)), 201


@bp.patch("/campaigns/<int:campaign_id>")
@admin_required()
def update_campaign(campaign_id):
    d = _parse(request.get_json(silent=True), True)
    admin = current_admin()
    with transaction():
        cur = query("SELECT id, title FROM campaigns WHERE id = %s FOR UPDATE", (campaign_id,), one=True)
        if not cur:
            raise ApiError(404, "Campaign not found.")
        cols = [c for c in ("title", "description", "max_price", "starts_at", "is_active") if c in d and not (c == "starts_at" and d[c] is None)]
        if cols:
            execute("UPDATE campaigns SET " + ", ".join(f"{c} = %s" for c in cols) + " WHERE id = %s", [d[c] for c in cols] + [campaign_id])
        if "products" in d:
            _save_products(campaign_id, d["products"])
        audit(admin, "UPDATE", "campaign", campaign_id, cur["title"])
        bump_menu_version()
    return jsonify(next(c for c in _build(False) if c["id"] == campaign_id))


@bp.delete("/campaigns/<int:campaign_id>")
@admin_required("OWNER")
def delete_campaign(campaign_id):
    admin = current_admin()
    with transaction():
        cur = query("SELECT id, title FROM campaigns WHERE id = %s FOR UPDATE", (campaign_id,), one=True)
        if not cur:
            raise ApiError(404, "Campaign not found.")
        execute("DELETE FROM campaigns WHERE id = %s", (campaign_id,))
        audit(admin, "DELETE", "campaign", campaign_id, cur["title"])
        bump_menu_version()
    return "", 204
