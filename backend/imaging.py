"""Fotoğraf yükleme: gerçekten görüntü olduğunu doğrular, EXIF'i temizler, boyutlandırır, WebP kaydeder."""
import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError

from utils import ApiError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_SIDE = 1600


def save_upload(file_storage) -> str:
    if not file_storage or not file_storage.filename:
        raise ApiError(422, "Please choose an image.", {"image": "An image file is required."})
    try:
        img = Image.open(file_storage.stream)
        fmt = img.format
        if img.width * img.height > 25_000_000:
            raise ApiError(422, "Image dimensions are too large (max 25 megapixels).")
        img.verify()
        file_storage.stream.seek(0)
        img = Image.open(file_storage.stream)
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise ApiError(422, "That file is not a valid image.", {"image": "Upload a JPG, PNG or WebP image."})
    if fmt not in ALLOWED_FORMATS:
        raise ApiError(422, "Unsupported image type.", {"image": "Upload a JPG, PNG or WebP image."})
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        background = Image.new("RGB", img.size, (251, 244, 232))
        img = img.convert("RGBA")
        background.paste(img, mask=img.split()[-1])
        img = background
    else:
        img = img.convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    folder: Path = current_app.config["UPLOAD_DIR"]
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.webp"
    img.save(folder / name, "WEBP", quality=82, method=4)
    return f"/uploads/{name}"


def delete_upload(url: str | None):
    """Sadece /uploads/ altındaki dosyaları siler (seed edilen /img/ dosyalarına dokunmaz)."""
    if not url or not url.startswith("/uploads/"):
        return
    path = current_app.config["UPLOAD_DIR"] / Path(url).name
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass
