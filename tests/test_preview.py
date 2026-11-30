"""Standard-library HTTP smoke tests against a running local preview."""
import json
import os
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError

BASE = 'http://127.0.0.1:' + os.environ.get('PREVIEW_PORT','8000')

def get(path):
    with urlopen(BASE + path, timeout=5) as response:
        return response.status, response.headers, response.read()

class PreviewTests(unittest.TestCase):
    def test_pages(self):
        for path in ('/', '/menu', '/menu/desserts', '/venue', '/organizasyon', '/location'):
            status, _, body = get(path)
            self.assertEqual(status, 200)
            self.assertIn(b'LOCAL DEMO', body)
            self.assertIn(b'/css/styles.css', body)
    def test_assets(self):
        for path in ('/css/styles.css','/js/core.js','/js/home.js','/js/menu.js','/js/venue.js','/js/events.js','/js/location.js','/img/cafe-interior.jpg','/favicon.svg'):
            self.assertEqual(get(path)[0], 200)
    def test_data(self):
        for path, count in [('/api/products',92),('/api/products?category=desserts',13),('/api/products?category=desserts&daily=1',0),('/api/categories',8),('/api/gallery',4),('/api/campaigns',1)]:
            self.assertEqual(len(json.loads(get(path)[2])), count)
    def test_actual_prices(self):
        products = json.loads(get('/api/products')[2]); by = {p['name']:p for p in products}
        for name, price in [('Americano',160),('Latte',180),('Ice Latte',180),('Cookie',100),('Cedric Limon',250),('Su',30),('Bardak Çay',50),('Kuzu Kulağı',220)]:
            self.assertEqual(by[name]['variants'][0]['price'],price)
        self.assertTrue(all(len(p['variants'])==1 and not p['tags'] for p in products))
        campaign=json.loads(get('/api/campaigns')[2])[0]
        self.assertEqual(campaign['max_price'],350)
        self.assertEqual(campaign['products'],[])
    def test_settings(self):
        data=json.loads(get('/api/settings')[2]); self.assertFalse(data['events_enabled']); self.assertEqual(len(data['hours']),7)
        with self.assertRaises(HTTPError) as e: urlopen(Request(BASE+'/api/settings',data=b'{}',method='PUT'),timeout=5)
        self.assertEqual(e.exception.code,403)
    def test_read_only(self):
        for path in ('/api/events','/api/auth/login','/api/products'):
            with self.assertRaises(HTTPError) as e:
                urlopen(Request(BASE+path, data=b'{}', method='POST'), timeout=5)
            self.assertEqual(e.exception.code,403)
        with self.assertRaises(HTTPError) as e:
            get('/api/auth/me')
        self.assertEqual(e.exception.code,403)
        self.assertIn(b'Preview only', get('/admin')[2])
    def test_organization_form_and_public_navigation(self):
        html = get('/organizasyon')[2].decode('utf-8')
        for field in ('contact_name','purpose','event_date','party_size','phone','email','message'):
            self.assertIn(f'name="{field}"', html)
        self.assertIn('id="event-fields" class="form event-fields" disabled', html)
        chrome = get('/js/core.js')[2].decode('utf-8')
        self.assertNotIn('href: "/admin"', chrome)
        self.assertIn('/organizasyon', chrome)
        for path in ('/', '/menu', '/venue', '/location', '/organizasyon'):
            self.assertNotIn(b'href="/admin', get(path)[2])
    def test_no_source_exposure(self):
        for path in ('/backend/config.py','/database/schema.sql','/css/../backend/config.py'):
            with self.assertRaises(HTTPError) as e: get(path)
            self.assertEqual(e.exception.code,404)

if __name__=='__main__': unittest.main(verbosity=2)
