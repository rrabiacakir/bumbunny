from flask import Blueprint, jsonify, request

from db import execute, query, transaction
from imaging import delete_upload, save_upload
from security import admin_required, current_admin
from utils import ApiError, audit, bump_menu_version, cached, json_response
from validators import Validator

bp = Blueprint("gallery", __name__, url_prefix="/api")


def _all():
    return query("SELECT id, url, caption, sort_order FROM gallery_images ORDER BY sort_order, id")


@bp.get("/gallery")
def list_gallery():
    data, state = cached(("gallery",), _all)
    return json_response(data, cache_state=state)


@bp.post("/gallery")
@admin_required()
def add_gallery_image():
    admin = current_admin()
    caption = Validator({"caption": request.form.get("caption", "")}).string("caption", 120, required=False).done()["caption"]
    url = save_upload(request.files.get("image"))
    try:
        with transaction():
            order = query("SELECT COALESCE(MAX(sort_order),0)+10 AS n FROM gallery_images", one=True)["n"]
            gid, _ = execute("INSERT INTO gallery_images (url, caption, sort_order) VALUES (%s,%s,%s)", (url, caption, order))
            audit(admin, "CREATE", "gallery_image", gid, caption)
            bump_menu_version()
    except BaseException:
        delete_upload(url)
        raise
    return jsonify(query("SELECT id, url, caption, sort_order FROM gallery_images WHERE id = %s", (gid,), one=True)), 201


@bp.delete("/gallery/<int:image_id>")
@admin_required()
def delete_gallery_image(image_id):
    admin = current_admin()
    with transaction():
        img = query("SELECT id, url, caption FROM gallery_images WHERE id = %s FOR UPDATE", (image_id,), one=True)
        if not img:
            raise ApiError(404, "Image not found.")
        execute("DELETE FROM gallery_images WHERE id = %s", (image_id,))
        audit(admin, "DELETE", "gallery_image", image_id, img["caption"])
        bump_menu_version()
    delete_upload(img["url"])
    return "", 204
