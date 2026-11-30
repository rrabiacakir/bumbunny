from flask import Blueprint, jsonify, request

from db import execute, query, transaction
from imaging import delete_upload, save_upload
from security import admin_required, current_admin
from utils import ApiError, audit, bump_menu_version, cached, json_response
from validators import Validator

bp = Blueprint("products", __name__, url_prefix="/api")

SELECT_PRODUCTS = """
  SELECT p.id, p.name, p.description, p.origin, p.is_daily, p.is_available, p.category_id,
         c.name AS category_name, c.slug AS category_slug
  FROM products p JOIN categories c ON c.id = p.category_id
"""
ORDER = " ORDER BY c.sort_order, c.id, p.is_daily DESC, p.name"


def _fetch(where="", args=()):
    rows = query(SELECT_PRODUCTS + where + ORDER, args)
    if not rows:
        return []
    ids = [r["id"] for r in rows]
    marks = ",".join(["%s"] * len(ids))
    variants = query(f"SELECT id, product_id, label, price FROM product_variants WHERE product_id IN ({marks}) ORDER BY id", ids)
    images = query(f"SELECT id, product_id, url, is_cover FROM product_images WHERE product_id IN ({marks}) ORDER BY is_cover DESC, id", ids)
    tags = query(
        f"SELECT pt.product_id, t.id, t.name, t.type FROM product_tags pt JOIN tags t ON t.id = pt.tag_id "
        f"WHERE pt.product_id IN ({marks}) ORDER BY t.name", ids)
    by = {r["id"]: {
        "id": r["id"], "name": r["name"], "description": r["description"], "origin": r["origin"],
        "is_daily": bool(r["is_daily"]), "is_available": bool(r["is_available"]),
        "category": {"id": r["category_id"], "name": r["category_name"], "slug": r["category_slug"]},
        "variants": [], "images": [], "tags": [], "cover": None,
    } for r in rows}
    for v in variants:
        by[v["product_id"]]["variants"].append({"id": v["id"], "label": v["label"], "price": float(v["price"])})
    for i in images:
        p = by[i["product_id"]]
        p["images"].append({"id": i["id"], "url": i["url"], "is_cover": bool(i["is_cover"])})
        if i["is_cover"] and not p["cover"]:
            p["cover"] = i["url"]
    for p in by.values():
        if not p["cover"] and p["images"]:
            p["cover"] = p["images"][0]["url"]
    for t in tags:
        by[t["product_id"]]["tags"].append({"id": t["id"], "name": t["name"], "type": t["type"]})
    return [by[r["id"]] for r in rows]


def fetch_one(product_id):
    rows = _fetch(" WHERE p.id = %s", (product_id,))
    return rows[0] if rows else None


def _list(category: str, daily: bool):
    where, args = [], []
    if category:
        where.append("(c.slug = %s OR c.parent_id = (SELECT id FROM categories WHERE slug = %s))")
        args += [category, category]
    if daily:
        where.append("p.is_daily = 1")
    return _fetch((" WHERE " + " AND ".join(where)) if where else "", args)


@bp.get("/products")
def list_products():
    category = request.args.get("category", "").strip()[:60]
    daily = request.args.get("daily") == "1"
    data, state = cached(("products", category, daily), lambda: _list(category, daily))
    return json_response(data, cache_state=state)


@bp.get("/products/<int:product_id>")
def get_product(product_id):
    product = fetch_one(product_id)
    if not product:
        raise ApiError(404, "Product not found.")
    return json_response(product)


# ------------------------------------------------------------------ doğrulama
def parse_product(payload, partial: bool):
    v = Validator(payload, partial)
    if not isinstance(payload, dict):
        return v.done()
    v.string("name", 80).integer("category_id", 1).string("description", 500, required=False)
    v.string("origin", 40, required=False).boolean("is_daily").boolean("is_available", default=True)
    v.id_list("tag_ids")
    out = v.out
    if "variants" in (payload or {}) or not partial:
        raw = (payload or {}).get("variants")
        clean = []
        if not isinstance(raw, list) or not 1 <= len(raw) <= 6:
            v.errors["variants"] = "Add between 1 and 6 sizes/prices."
        else:
            for n, item in enumerate(raw):
                item = item if isinstance(item, dict) else {}
                sub = Validator(item).string("label", 30).decimal("price")
                if sub.errors:
                    v.errors["variants"] = f"Row {n + 1}: " + "; ".join(f"{k} – {m}" for k, m in sub.errors.items())
                    break
                clean.append(sub.out)
        out["variants"] = clean
    return v.done()


def _require_category(category_id):
    if not query("SELECT id FROM categories WHERE id = %s", (category_id,), one=True):
        raise ApiError(422, "Unknown category.", {"category_id": "Choose an existing category."})


def _save_variants(product_id, variants):
    execute("DELETE FROM product_variants WHERE product_id = %s", (product_id,))
    for item in variants:
        execute("INSERT INTO product_variants (product_id, label, price) VALUES (%s,%s,%s)",
                (product_id, item["label"], item["price"]))


def _save_tags(product_id, tag_ids):
    execute("DELETE FROM product_tags WHERE product_id = %s", (product_id,))
    if tag_ids:
        found = {r["id"] for r in query("SELECT id FROM tags WHERE id IN (%s)" % ",".join(["%s"] * len(tag_ids)), tag_ids)}
        for tid in tag_ids:
            if tid in found:
                execute("INSERT INTO product_tags (product_id, tag_id) VALUES (%s,%s)", (product_id, tid))


@bp.post("/products")
@admin_required()
def create_product():
    d = parse_product(request.get_json(silent=True), partial=False)
    admin = current_admin()
    with transaction():
        _require_category(d["category_id"])
        pid, _ = execute(
            "INSERT INTO products (category_id, name, description, origin, is_daily, is_available) VALUES (%s,%s,%s,%s,%s,%s)",
            (d["category_id"], d["name"], d["description"], d["origin"], d["is_daily"], d["is_available"]))
        _save_variants(pid, d["variants"])
        _save_tags(pid, d["tag_ids"])
        audit(admin, "CREATE", "product", pid, d["name"])
        bump_menu_version()
    return jsonify(fetch_one(pid)), 201


@bp.patch("/products/<int:product_id>")
@admin_required()
def update_product(product_id):
    d = parse_product(request.get_json(silent=True), partial=True)
    admin = current_admin()
    with transaction():
        current = query("SELECT id, name FROM products WHERE id = %s FOR UPDATE", (product_id,), one=True)
        if not current:
            raise ApiError(404, "Product not found.")
        if "category_id" in d:
            _require_category(d["category_id"])
        cols = [c for c in ("name", "category_id", "description", "origin", "is_daily", "is_available") if c in d]
        if cols:  # sütun adları sabit beyaz listeden gelir; değerler parametre ile bağlanır
            execute("UPDATE products SET " + ", ".join(f"{c} = %s" for c in cols) + " WHERE id = %s",
                    [d[c] for c in cols] + [product_id])
        if "variants" in d:
            _save_variants(product_id, d["variants"])
        if "tag_ids" in d:
            _save_tags(product_id, d["tag_ids"])
        audit(admin, "UPDATE", "product", product_id, f"{current['name']}: " + ", ".join(sorted(d)))
        bump_menu_version()
    return jsonify(fetch_one(product_id))


@bp.delete("/products/<int:product_id>")
@admin_required()
def delete_product(product_id):
    admin = current_admin()
    with transaction():
        current = query("SELECT id, name FROM products WHERE id = %s FOR UPDATE", (product_id,), one=True)
        if not current:
            raise ApiError(404, "Product not found.")
        urls = [r["url"] for r in query("SELECT url FROM product_images WHERE product_id = %s", (product_id,))]
        execute("DELETE FROM products WHERE id = %s", (product_id,))
        audit(admin, "DELETE", "product", product_id, current["name"])
        bump_menu_version()
    for url in urls:
        delete_upload(url)
    return "", 204


# ------------------------------------------------------------------ ürün fotoğrafları
@bp.post("/products/<int:product_id>/images")
@admin_required()
def add_product_image(product_id):
    admin = current_admin()
    if not query("SELECT id FROM products WHERE id = %s", (product_id,), one=True):
        raise ApiError(404, "Product not found.")
    url = save_upload(request.files.get("image"))
    try:
        with transaction():
            has_cover = query("SELECT id FROM product_images WHERE product_id = %s AND is_cover = 1", (product_id,), one=True)
            wants_cover = request.form.get("is_cover") in ("1", "true", "on")
            if wants_cover and has_cover:
                execute("UPDATE product_images SET is_cover = 0 WHERE product_id = %s", (product_id,))
            iid, _ = execute("INSERT INTO product_images (product_id, url, is_cover) VALUES (%s,%s,%s)",
                             (product_id, url, 1 if (wants_cover or not has_cover) else 0))
            audit(admin, "CREATE", "product_image", iid, f"product {product_id}")
            bump_menu_version()
    except BaseException:
        delete_upload(url)
        raise
    return jsonify(fetch_one(product_id)), 201


@bp.delete("/products/<int:product_id>/images/<int:image_id>")
@admin_required()
def delete_product_image(product_id, image_id):
    admin = current_admin()
    with transaction():
        img = query("SELECT id, url, is_cover FROM product_images WHERE id = %s AND product_id = %s", (image_id, product_id), one=True)
        if not img:
            raise ApiError(404, "Image not found.")
        execute("DELETE FROM product_images WHERE id = %s", (image_id,))
        if img["is_cover"]:
            execute("UPDATE product_images SET is_cover = 1 WHERE product_id = %s ORDER BY id LIMIT 1", (product_id,))
        audit(admin, "DELETE", "product_image", image_id, f"product {product_id}")
        bump_menu_version()
    delete_upload(img["url"])
    return "", 204
