from flask import Blueprint, jsonify, request

from db import execute, query, transaction
from security import admin_required, current_admin
from utils import ApiError, audit, bump_menu_version, cached, json_response, slugify
from validators import Validator

bp = Blueprint("categories", __name__, url_prefix="/api")


def _all():
    rows = query(
        """SELECT c.id, c.parent_id, c.name, c.slug, c.sort_order, COUNT(p.id) AS product_count
           FROM categories c LEFT JOIN products p ON p.category_id = c.id
           GROUP BY c.id ORDER BY c.sort_order, c.id""")
    return [dict(r, product_count=int(r["product_count"])) for r in rows]


@bp.get("/categories")
def list_categories():
    data, state = cached(("categories",), _all)
    return json_response(data, cache_state=state)


@bp.get("/tags")
def list_tags():
    data, state = cached(("tags",), lambda: query("SELECT id, name, type FROM tags ORDER BY type, name"))
    return json_response(data, cache_state=state)


def _unique_slug(name, ignore_id=None):
    base = slugify(name)[:55]
    slug, n = base, 2
    while True:
        row = query("SELECT id FROM categories WHERE slug = %s", (slug,), one=True)
        if not row or row["id"] == ignore_id:
            return slug
        slug, n = f"{base}-{n}", n + 1


def _parse(payload, partial):
    return Validator(payload, partial).string("name", 60).integer("parent_id", 1, required=False).integer("sort_order", 0, 999, required=False).done()


@bp.post("/categories")
@admin_required()
def create_category():
    d = _parse(request.get_json(silent=True), False)
    admin = current_admin()
    with transaction():
        if d["parent_id"] and not query("SELECT id FROM categories WHERE id = %s", (d["parent_id"],), one=True):
            raise ApiError(422, "Unknown parent category.", {"parent_id": "Choose an existing category."})
        if d["sort_order"] is None:
            d["sort_order"] = (query("SELECT COALESCE(MAX(sort_order),0)+10 AS n FROM categories", one=True))["n"]
        cid, _ = execute("INSERT INTO categories (parent_id, name, slug, sort_order) VALUES (%s,%s,%s,%s)",
                         (d["parent_id"], d["name"], _unique_slug(d["name"]), d["sort_order"]))
        audit(admin, "CREATE", "category", cid, d["name"])
        bump_menu_version()
    return jsonify(query("SELECT id, parent_id, name, slug, sort_order FROM categories WHERE id = %s", (cid,), one=True)), 201


@bp.patch("/categories/<int:category_id>")
@admin_required()
def update_category(category_id):
    d = _parse(request.get_json(silent=True), True)
    admin = current_admin()
    with transaction():
        cur = query("SELECT id, name FROM categories WHERE id = %s FOR UPDATE", (category_id,), one=True)
        if not cur:
            raise ApiError(404, "Category not found.")
        if d.get("parent_id") == category_id:
            raise ApiError(422, "A category cannot be its own parent.", {"parent_id": "Invalid parent."})
        if "sort_order" in d and d["sort_order"] is None:
            raise ApiError(422, "Order cannot be empty.", {"sort_order": "Enter a whole number."})
        parent = d.get("parent_id")
        seen = {category_id}
        while parent is not None:
            if parent in seen:
                raise ApiError(422, "Invalid parent category.", {"parent_id": "Category cycle is not allowed."})
            seen.add(parent)
            row = query("SELECT parent_id FROM categories WHERE id = %s", (parent,), one=True)
            if not row:
                raise ApiError(422, "Unknown parent category.", {"parent_id": "Choose an existing category."})
            parent = row["parent_id"]
        sets, args = [], []
        for col in ("name", "parent_id", "sort_order"):
            if col in d:
                sets.append(f"{col} = %s"); args.append(d[col])
        if "name" in d:
            sets.append("slug = %s"); args.append(_unique_slug(d["name"], category_id))
        if sets:
            execute("UPDATE categories SET " + ", ".join(sets) + " WHERE id = %s", args + [category_id])
        audit(admin, "UPDATE", "category", category_id, cur["name"])
        bump_menu_version()
    return jsonify(query("SELECT id, parent_id, name, slug, sort_order FROM categories WHERE id = %s", (category_id,), one=True))


@bp.delete("/categories/<int:category_id>")
@admin_required("OWNER")
def delete_category(category_id):
    admin = current_admin()
    with transaction():
        cur = query("SELECT id, name FROM categories WHERE id = %s FOR UPDATE", (category_id,), one=True)
        if not cur:
            raise ApiError(404, "Category not found.")
        used = query("SELECT COUNT(*) AS n FROM products WHERE category_id = %s", (category_id,), one=True)["n"]
        if used:
            raise ApiError(409, f"This category still has {used} product(s). Move or delete them first.")
        execute("DELETE FROM categories WHERE id = %s", (category_id,))
        audit(admin, "DELETE", "category", category_id, cur["name"])
        bump_menu_version()
    return "", 204
