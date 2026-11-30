"""Shared default settings and validation, without database dependencies."""
import re
from urllib.parse import urlsplit

DAYS = ('mon','tue','wed','thu','fri','sat','sun')
DEFAULTS = {'address':'Balatçık, 8911/6. Sk. No: 3/A, 35620 Çiğli/İzmir',
            'instagram':'https://www.instagram.com/bumbunnycoffee/', 'phone':'', 'whatsapp':'',
            'announcement':'', 'hours':{day:'' for day in DAYS}, 'events_enabled':False}

def validate_settings(data):
    if not isinstance(data, dict) or set(data) != set(DEFAULTS):
        raise ValueError('Invalid settings fields.')
    result = {}
    for key, maximum in [('address',250),('instagram',200),('phone',25),('whatsapp',25),('announcement',250)]:
        value = data[key]
        if not isinstance(value,str) or len(value)>maximum:
            raise ValueError(f'Invalid {key}.')
        result[key] = value.strip()
    if not result['address']:
        raise ValueError('Address is required.')
    if result['instagram']:
        url = urlsplit(result['instagram'])
        if url.scheme != 'https' or url.netloc not in ('www.instagram.com','instagram.com'):
            raise ValueError('Use an HTTPS Instagram profile URL.')
    for key in ('phone','whatsapp'):
        if result[key] and not re.fullmatch(r'\+[1-9][0-9]{7,14}',result[key]):
            raise ValueError(f'{key}: use international format, e.g. +90… (digits only).')
    hours = data['hours']
    if not isinstance(hours,dict) or set(hours)!=set(DAYS):
        raise ValueError('Provide all seven weekdays.')
    for value in hours.values():
        if not isinstance(value,str) or (value not in ('','closed') and (not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d-(?:[01]\d|2[0-3]):[0-5]\d',value) or value[:5]==value[6:])):
            raise ValueError('Hours: HH:MM-HH:MM, closed, or blank (unknown).')
    if type(data['events_enabled']) is not bool:
        raise ValueError('Invalid events setting.')
    result.update(hours=hours,events_enabled=data['events_enabled'])
    return result
