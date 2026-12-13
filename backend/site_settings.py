"""Shared default settings and validation, without database dependencies."""
import re
from urllib.parse import urlsplit

DAYS = ('mon','tue','wed','thu','fri','sat','sun')
DEFAULTS = {'address':'Balatçık, 8911/6. Sk. No: 3/A, 35620 Çiğli/İzmir',
            'instagram':'https://www.instagram.com/bumbunnycoffee/', 'phone':'', 'whatsapp':'',
            'announcement':'', 'hours':{day:'' for day in DAYS}, 'events_enabled':False}

SITE_IMAGE_SLOTS = ('home', 'event', 'logo')
DEFAULTS['site_images'] = {slot: '' for slot in SITE_IMAGE_SLOTS}

def validate_settings(data):
    # Existing installations lack site_images; preserve settings with default slots.
    if not isinstance(data, dict) or set(data) not in (set(DEFAULTS), set(DEFAULTS) - {'site_images'}):
        raise ValueError('Geçersiz işletme ayarları.')
    images = data.get('site_images', DEFAULTS['site_images'])
    if not isinstance(images, dict) or set(images) != set(SITE_IMAGE_SLOTS):
        raise ValueError('Geçersiz site görselleri.')
    if any(not isinstance(url, str) or (url and not re.fullmatch(r'/uploads/[a-f0-9]{32}\.webp', url)) for url in images.values()):
        raise ValueError('Geçersiz görsel adresi.')
    result = {}
    for key, maximum in [('address',250),('instagram',200),('phone',25),('whatsapp',25),('announcement',250)]:
        value = data[key]
        if not isinstance(value,str) or len(value)>maximum:
            raise ValueError(f'Geçersiz {key}.')
        result[key] = value.strip()
    if not result['address']:
        raise ValueError('Adres zorunludur.')
    if result['instagram']:
        url = urlsplit(result['instagram'])
        if url.scheme != 'https' or url.netloc not in ('www.instagram.com','instagram.com'):
            raise ValueError('HTTPS Instagram profil adresi kullanın.')
    for key in ('phone','whatsapp'):
        if result[key] and not re.fullmatch(r'\+[1-9][0-9]{7,14}',result[key]):
            raise ValueError(f'{key}: uluslararası biçim kullanın, örn. +90… (yalnızca rakam).')
    hours = data['hours']
    if not isinstance(hours,dict) or set(hours)!=set(DAYS):
        raise ValueError('Haftanın yedi günü için bilgi girin.')
    for value in hours.values():
        if not isinstance(value,str) or (value not in ('','closed') and (not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d-(?:[01]\d|2[0-3]):[0-5]\d',value) or value[:5]==value[6:])):
            raise ValueError('Saatler SS:DD-SS:DD, closed veya boş olmalı.')
    if type(data['events_enabled']) is not bool:
        raise ValueError('Geçersiz organizasyon ayarı.')
    result.update(hours=dict(hours),events_enabled=data['events_enabled'],site_images=dict(images))
    return result
