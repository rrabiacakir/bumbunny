"""Read-only local preview; no Flask, database, accounts or email."""
import json
import os
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from backend import seed_data as seed
from backend.site_settings import DEFAULTS

ROOT = Path(__file__).resolve().parent / 'frontend'
CATEGORIES = [{'id': i, 'name': name, 'slug': slug, 'sort_order': order, 'parent_id': None,
               'product_count': sum(p[0] == slug for p in seed.PRODUCTS)}
              for i, (name, slug, order) in enumerate(seed.CATEGORIES, 1)]
CATS = {c['slug']: c for c in CATEGORIES}
TAGS = {name: {'id': i, 'name': name, 'type': typ} for i, (name, typ) in enumerate(seed.TAGS, 1)}
PRODUCTS = [{'id': i, 'name': name, 'description': desc, 'origin': origin, 'is_daily': bool(daily), 'is_available': True,
             'category': {k: CATS[slug][k] for k in ('id', 'name', 'slug')},
             'variants': [{'id': j, 'label': label, 'price': price} for j, (label, price) in enumerate(variants, 1)],
             'tags': [TAGS[t] for t in tags], 'cover': None, 'images': []}
            for i, (slug, name, desc, origin, daily, variants, tags) in enumerate(seed.PRODUCTS, 1)]
GALLERY = [{'id': i, 'url': url, 'caption': caption, 'sort_order': i * 10} for i, (url, caption) in enumerate(seed.GALLERY, 1)]
BY_NAME = {p['name']: p for p in PRODUCTS}
CAMPAIGN = {k: seed.CAMPAIGN[k] for k in ('title', 'description', 'max_price')}
CAMPAIGN.update(id=1, is_active=True, products=[{'product_id': BY_NAME[n]['id'], 'name': n, 'role': role, 'is_available': True}
                 for role, key in [('DESSERT', 'desserts'), ('DRINK', 'drinks')] for n in seed.CAMPAIGN[key]])

class Preview(BaseHTTPRequestHandler):
    def send(self, status, data, kind='application/json'):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data: https:; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self'; frame-src https://www.google.com https://maps.google.com; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        path, q = url.path, parse_qs(url.query)
        if path == '/api/products':
            slug = q.get('category', [''])[0]
            return self.send(200, [p for p in PRODUCTS if (not slug or p['category']['slug'] == slug) and (q.get('daily') != ['1'] or p['is_daily'])])
        data = {'/api/settings': DEFAULTS, '/api/categories': CATEGORIES, '/api/gallery': GALLERY, '/api/campaigns': [CAMPAIGN], '/api/health': {'status': 'preview', 'database': False}}
        if path in data: return self.send(200, data[path])
        if path.startswith('/api/'): return self.send(403, {'error': 'Read-only preview. Start Flask and MySQL for admin operations.'})
        if path.startswith('/admin'):
            return self.send(200, b'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/css/styles.css"><title>Preview only</title><main class="wrap"><section><h1>Preview only</h1><p>Administration requires the Flask and MySQL server. No accounts or personal data are accepted in this preview.</p><a class="btn btn-dark" href="/">Back to the website</a></section></main></html>', 'text/html; charset=utf-8')
        pages = {'/': 'index.html', '/menu': 'menu.html', '/venue': 'venue.html', '/organizasyon': 'events.html', '/location': 'location.html'}
        if path.startswith('/menu/'): path = '/menu'
        name = pages.get(path)
        if name:
            html = (ROOT / name).read_text(encoding='utf-8')
            html = html.replace('<body>', '<body data-preview="true"><div class="demo-notice" role="status">LOCAL DEMO · Prices transcribed from the supplied photo; availability and campaign terms need confirmation.</div>', 1)
            return self.send(200, html.encode('utf-8'), 'text/html; charset=utf-8')
        if path == '/favicon.svg': path = '/img/favicon.svg'
        file = (ROOT / path.lstrip('/')).resolve()
        if path.startswith(('/css/', '/js/', '/img/')) and file.is_relative_to(ROOT) and file.is_file():
            return self.send(200, file.read_bytes(), mimetypes.guess_type(file)[0] or 'application/octet-stream')
        return self.send(404, {'error': 'Not found'})

    def do_POST(self):
        self.send(403, {'error': 'Read-only preview. No information was saved or sent.'})
    do_PATCH = do_DELETE = do_PUT = do_POST

if __name__ == '__main__':
    port = int(os.environ.get('PREVIEW_PORT', '8000'))
    print(f'Read-only preview: http://127.0.0.1:{port}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), Preview).serve_forever()
