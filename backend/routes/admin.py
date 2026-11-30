from flask import Blueprint, jsonify, request

from db import query
from security import admin_required

bp = Blueprint("admin", __name__, url_prefix="/api")


@bp.get("/audit-logs")
@admin_required("OWNER")
def audit_logs():
    try:
        limit = min(max(int(request.args.get("limit", 100)), 1), 500)
    except ValueError:
        limit = 100
    rows = query(
        """SELECT a.id, a.action, a.entity, a.entity_id, a.details, a.created_at, u.username AS admin
           FROM audit_logs a LEFT JOIN admin_users u ON u.id = a.admin_id
           ORDER BY a.id DESC LIMIT %s""", (limit,))
    for r in rows:
        r["created_at"] = r["created_at"].strftime("%Y-%m-%d %H:%M:%S")
    return jsonify(rows)

from flask import send_file, current_app
from db import execute, transaction
from security import current_admin
from utils import ApiError, audit, bump_menu_version
from pricing import bulk_prices
from io import BytesIO
from urllib.parse import urlsplit

@bp.get('/dashboard')
@admin_required()
def dashboard():
    return jsonify(query("""SELECT
       (SELECT COUNT(*) FROM products WHERE is_available=1) AS available,
       (SELECT COUNT(*) FROM products WHERE is_available=0) AS sold_out,
       (SELECT COUNT(*) FROM campaigns WHERE is_active=1 AND starts_at<=NOW()) AS campaigns,
       (SELECT COUNT(*) FROM event_requests WHERE status='PENDING') AS pending,
       (SELECT COUNT(*) FROM event_requests WHERE status='APPROVED' AND event_date>=NOW()) AS upcoming""",one=True))

@bp.post('/bulk-prices')
@admin_required('OWNER')
def change_prices():
    data=request.get_json(silent=True)
    if not isinstance(data,dict) or type(data.get('apply')) is not bool or (data.get('category_id') is not None and (type(data['category_id']) is not int or data['category_id']<1)):
        raise ApiError(422,'Invalid bulk price request.')
    category=data.get('category_id')
    with transaction():
        rows=query('SELECT v.id, v.price, v.label, p.name FROM product_variants v JOIN products p ON p.id=v.product_id'+(' WHERE p.category_id=%s' if category else '')+' ORDER BY v.id'+(' FOR UPDATE' if data['apply'] else ''),(category,) if category else ())
        if not rows:
            raise ApiError(422,'No prices found.')
        try:
            changes=bulk_prices(rows,data.get('percent'))
        except ValueError as exc:
            raise ApiError(422,str(exc))
        if data['apply']:
            if data.get('expected')!=changes:
                raise ApiError(409,'Prices changed. Preview again before applying.')
            for row in changes:
                execute('UPDATE product_variants SET price=%s WHERE id=%s',(row['new'],row['id']))
            audit(current_admin(),'UPDATE','product',None,f"Bulk price change: {data['percent']}%; category={category}; variants={len(changes)}")
            bump_menu_version()
    return jsonify({'changes':changes,'applied':data['apply']})

@bp.get('/menu-qr')
@admin_required()
def menu_qr():
    import qrcode
    base=current_app.config.get('PUBLIC_BASE_URL','').rstrip('/')
    url=urlsplit(base)
    if url.scheme!='https' or not url.hostname or url.username or url.password or url.path or url.query or url.fragment:
        raise ApiError(422,'Configure PUBLIC_BASE_URL with the live HTTPS domain first.')
    qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=14,border=4)
    qr.add_data(base+'/menu'); qr.make(fit=True)
    image=qr.make_image(fill_color='black',back_color='white')
    out=BytesIO(); image.save(out,format='PNG'); out.seek(0)
    return send_file(out,mimetype='image/png',as_attachment=True,download_name='bum-bunny-menu-qr.png',max_age=0)
