import copy
import unittest
from decimal import Decimal
from backend.site_settings import DEFAULTS, validate_settings
from backend.pricing import bulk_prices
from backend.event_policy import collection_policy
from backend import seed_data as seed

class LogicTests(unittest.TestCase):
    def test_seed(self):
        self.assertEqual(len(seed.PRODUCTS),92)
        self.assertEqual(len({p[1] for p in seed.PRODUCTS}),92)
        self.assertEqual(len(seed.CATEGORIES),8)
        self.assertEqual(seed.CAMPAIGN['max_price'],350)
        self.assertFalse(any(p[6] for p in seed.PRODUCTS))
    def test_settings_validation(self):
        d=copy.deepcopy(DEFAULTS); self.assertEqual(validate_settings(d),d)
        d['hours']['mon']='22:00-02:00'; d['phone']='+905551234567'; self.assertEqual(validate_settings(d),d)
        for bad in ['24:00-02:00','09:00-09:00','later']:
            d['hours']['mon']=bad
            with self.assertRaises(ValueError): validate_settings(d)
        d['hours']['mon']='closed'; d['instagram']='javascript:alert(1)'
        with self.assertRaises(ValueError): validate_settings(d)
        d['instagram']='https://www.instagram.com/bumbunnycoffee/'; d['events_enabled']='true'
        with self.assertRaises(ValueError): validate_settings(d)
    def test_site_images_backward_compatibility(self):
        legacy = copy.deepcopy(DEFAULTS)
        legacy.pop('site_images')
        self.assertEqual(validate_settings(legacy), DEFAULTS)
        data = copy.deepcopy(DEFAULTS)
        data['site_images']['home'] = '/uploads/' + 'a' * 32 + '.webp'
        self.assertEqual(validate_settings(data), data)
        for bad in ('https://example.com/photo.webp', '/uploads/../secret.webp', 'javascript:alert(1)'):
            data['site_images']['home'] = bad
            with self.assertRaises(ValueError):
                validate_settings(data)
    def test_event_policy(self):
        settings = copy.deepcopy(DEFAULTS)
        demo = {"DEMO_MODE":True}
        self.assertFalse(collection_policy(demo,settings)["enabled"])
        settings["events_enabled"] = True
        self.assertTrue(collection_policy(demo,settings)["enabled"])
        self.assertFalse(collection_policy({**demo,"PUBLIC_BASE_URL":"https://example.com"},settings)["enabled"])
        self.assertFalse(collection_policy({"DEMO_MODE":False},settings)["enabled"])
        self.assertFalse(collection_policy({"DEMO_MODE":False,"EVENT_PRIVACY_URL":"javascript:alert(1)"},settings)["enabled"])
        self.assertFalse(collection_policy({"DEMO_MODE":False,"EVENT_PRIVACY_URL":"https://example.com/privacy"},settings)["enabled"])
        self.assertTrue(collection_policy({"DEMO_MODE":False,"EVENT_PRIVACY_URL":"https://example.com/privacy","PUBLIC_BASE_URL":"https://example.com","COOKIE_SECURE":True},settings)["enabled"])
    def test_bulk(self):
        rows=[{'id':1,'price':Decimal('180.05'),'name':'Latte','label':'Regular'}]
        self.assertEqual(bulk_prices(rows,10)[0]['new'],'198.06')
        self.assertEqual(bulk_prices(rows,-10)[0]['new'],'162.05')
        for bad in ['NaN','Infinity',True,0,101,-91,{}]:
            with self.assertRaises(ValueError): bulk_prices(rows,bad)
        rows[0]['price']=Decimal('9999.99')
        with self.assertRaises(ValueError): bulk_prices(rows,100)

if __name__=='__main__': unittest.main()
