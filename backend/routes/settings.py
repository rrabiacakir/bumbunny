import json
from flask import Blueprint, jsonify, request
from db import query, execute, transaction
from imaging import save_upload, delete_upload
from security import admin_required, current_admin
from site_settings import DEFAULTS, SITE_IMAGE_SLOTS, COPY_FIELDS, validate_copy, validate_settings
from utils import ApiError, audit

bp = Blueprint('settings', __name__, url_prefix='/api')

def get_settings():
    row = query("SELECT value_json FROM site_settings WHERE id=1", one=True)
    return validate_settings(json.loads(row['value_json']) if row else DEFAULTS)

def _locked_settings():
    # Create the singleton if needed; serialize concurrent settings and image edits.
    execute("INSERT INTO site_settings (id,value_json) VALUES (1,%s) ON DUPLICATE KEY UPDATE id=id",
            (json.dumps(DEFAULTS, ensure_ascii=False),))
    row = query("SELECT value_json FROM site_settings WHERE id=1 FOR UPDATE", one=True)
    return validate_settings(json.loads(row['value_json']))

def _store(data):
    execute("UPDATE site_settings SET value_json=%s WHERE id=1",
            (json.dumps(data, ensure_ascii=False),))

@bp.get('/settings')
def read_settings():
    response = jsonify(get_settings())
    response.headers['Cache-Control'] = 'no-store'
    return response

@bp.put('/settings')
@admin_required('OWNER')
def update_settings():
    try:
        data = validate_settings(request.get_json(silent=True))
    except (ValueError, TypeError) as exc:
        raise ApiError(422, str(exc))
    with transaction():
        current = _locked_settings()
        data['site_images'] = current['site_images']
        data['site_copy'] = current['site_copy']
        _store(data)
        audit(current_admin(), 'UPDATE', 'site_settings', 1, 'Public business settings updated')
    return jsonify(data)

@bp.post('/settings/images/<slot>')
@admin_required('OWNER')
def update_site_image(slot):
    if slot not in SITE_IMAGE_SLOTS:
        raise ApiError(404, 'Görsel alanı bulunamadı.')
    url = save_upload(request.files.get('image'))
    try:
        with transaction():
            data = _locked_settings()
            old = data['site_images'][slot]
            data['site_images'][slot] = url
            _store(data)
            audit(current_admin(), 'UPDATE', 'site_settings', 1, 'Site image: ' + slot)
    except BaseException:
        delete_upload(url)
        raise
    if old and old not in data['site_images'].values():
        delete_upload(old)
    return jsonify(data['site_images'])

@bp.delete('/settings/images/<slot>')
@admin_required('OWNER')
def reset_site_image(slot):
    if slot not in SITE_IMAGE_SLOTS:
        raise ApiError(404, 'Görsel alanı bulunamadı.')
    with transaction():
        data = _locked_settings()
        old = data['site_images'][slot]
        data['site_images'][slot] = ''
        _store(data)
        audit(current_admin(), 'UPDATE', 'site_settings', 1, 'Reset site image: ' + slot)
    if old and old not in data['site_images'].values():
        delete_upload(old)
    return jsonify(data['site_images'])

@bp.get('/settings/content')
@admin_required('OWNER')
def read_content():
    response = jsonify({'fields': COPY_FIELDS, 'values': get_settings()['site_copy']})
    response.headers['Cache-Control'] = 'no-store'
    return response

@bp.put('/settings/content')
@admin_required('OWNER')
def update_content():
    payload = request.get_json(silent=True)
    try:
        changes = validate_copy(payload)
    except (ValueError, TypeError) as exc:
        raise ApiError(422, str(exc))
    with transaction():
        data = _locked_settings()
        # Merge only submitted fields so separate groups and concurrent image edits survive.
        for key in payload:
            data['site_copy'].pop(key, None)
        data['site_copy'].update(changes)
        _store(data)
        audit(current_admin(), 'UPDATE', 'site_settings', 1, 'Site copy: ' + ', '.join(sorted(payload)))
    return jsonify(data['site_copy'])
