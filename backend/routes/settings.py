import json
from flask import Blueprint, jsonify, request
from db import query, execute, transaction
from security import admin_required, current_admin
from site_settings import DEFAULTS, validate_settings
from utils import ApiError, audit

bp = Blueprint('settings', __name__, url_prefix='/api')

def get_settings():
    row = query("SELECT value_json FROM site_settings WHERE id=1",one=True)
    return validate_settings(json.loads(row['value_json'])) if row else DEFAULTS

@bp.get('/settings')
def read_settings():
    response = jsonify(get_settings())
    response.headers['Cache-Control']='no-store'
    return response

@bp.put('/settings')
@admin_required('OWNER')
def update_settings():
    try:
        data=validate_settings(request.get_json(silent=True))
    except (ValueError,TypeError) as exc:
        raise ApiError(422,str(exc))
    with transaction():
        execute('INSERT INTO site_settings (id,value_json) VALUES (1,%s) ON DUPLICATE KEY UPDATE value_json=VALUES(value_json)',(json.dumps(data,ensure_ascii=False),))
        audit(current_admin(),'UPDATE','site_settings',1,'Public business settings updated')
    return jsonify(data)
