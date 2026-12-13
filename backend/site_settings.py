"""Shared default settings and validation, without database dependencies."""
import re
from html import escape
from urllib.parse import urlsplit

DAYS = ('mon','tue','wed','thu','fri','sat','sun')
DEFAULTS = {'address':'Balatçık, 8911/6. Sk. No: 3/A, 35620 Çiğli/İzmir',
            'instagram':'https://www.instagram.com/bumbunnycoffee/', 'phone':'', 'whatsapp':'',
            'announcement':'', 'hours':{day:'' for day in DAYS}, 'events_enabled':False}

SITE_IMAGE_SLOTS = ('home', 'event', 'logo')
DEFAULTS['site_images'] = {slot: '' for slot in SITE_IMAGE_SLOTS}

# Allowlisted editable public copy; labels and defaults also drive the admin editor.
COPY_FIELDS = {
  "home.welcome": {
    "group": "Ana sayfa",
    "label": "Karşılama",
    "default": "Bum Bunny Coffee’ye hoş geldiniz",
    "max": 100
  },
  "home.intro": {
    "group": "Ana sayfa",
    "label": "Giriş açıklaması",
    "default": "Costa Coffee, tatlılar ve taş kemerleri, hasır lambaları ve çeşmesiyle kendine özgü bir mekân.",
    "max": 500
  },
  "home.desserts_button": {
    "group": "Ana sayfa",
    "label": "Tatlılar butonu",
    "default": "Tatlıları keşfet",
    "max": 50
  },
  "home.menu_button": {
    "group": "Ana sayfa",
    "label": "Menü butonu",
    "default": "Menüyü aç",
    "max": 50
  },
  "home.desserts_label": {
    "group": "Ana sayfa",
    "label": "Tatlı bölümü üst başlığı",
    "default": "Bum Bunny menüsü",
    "max": 100
  },
  "home.desserts_title": {
    "group": "Ana sayfa",
    "label": "Tatlı bölümü başlığı",
    "default": "Tatlı menümüz",
    "max": 120
  },
  "home.desserts_note": {
    "group": "Ana sayfa",
    "label": "Tatlı bölümü açıklaması",
    "default": "Güncel stok ve içerik bilgileri için işletmeye danışın.",
    "max": 300
  },
  "home.all_desserts": {
    "group": "Ana sayfa",
    "label": "Tüm tatlılar butonu",
    "default": "Tüm tatlılar",
    "max": 50
  },
  "home.cafe_label": {
    "group": "Ana sayfa",
    "label": "Kafe bölümü üst başlığı",
    "default": "Kafemiz",
    "max": 100
  },
  "home.cafe_title": {
    "group": "Ana sayfa",
    "label": "Kafe bölümü başlığı",
    "default": "Keyifli bir mola için",
    "max": 120
  },
  "home.feature_menu_title": {
    "group": "Ana sayfa",
    "label": "Menü kartı başlığı",
    "default": "Dijital menü",
    "max": 100
  },
  "home.feature_menu_desc": {
    "group": "Ana sayfa",
    "label": "Menü kartı açıklaması",
    "default": "Sıcak ve soğuk kahveler, frozen, milkshake ve tatlıları menüden keşfedin.",
    "max": 500
  },
  "home.feature_venue_title": {
    "group": "Ana sayfa",
    "label": "Mekân kartı başlığı",
    "default": "Kendine özgü bir mekân",
    "max": 100
  },
  "home.feature_venue_desc": {
    "group": "Ana sayfa",
    "label": "Mekân kartı açıklaması",
    "default": "Taş kemerler, çeşme ve sıcak bir atmosfer.",
    "max": 500
  },
  "home.feature_event_title": {
    "group": "Ana sayfa",
    "label": "Organizasyon kartı başlığı",
    "default": "Özel günler",
    "max": 100
  },
  "home.feature_event_desc": {
    "group": "Ana sayfa",
    "label": "Organizasyon kartı açıklaması",
    "default": "Doğum günü, grup buluşması ve özel günler için talep bırakın.",
    "max": 500
  },
  "home.event_button": {
    "group": "Ana sayfa",
    "label": "Organizasyon butonu",
    "default": "Organizasyon talebi",
    "max": 50
  },
  "home.gallery_label": {
    "group": "Ana sayfa",
    "label": "Galeri üst başlığı",
    "default": "Atmosfer",
    "max": 100
  },
  "home.gallery_title": {
    "group": "Ana sayfa",
    "label": "Galeri başlığı",
    "default": "Mekânı keşfedin",
    "max": 120
  },
  "home.gallery_button": {
    "group": "Ana sayfa",
    "label": "Galeri butonu",
    "default": "Galeriye bak",
    "max": 50
  },
  "home.visit_label": {
    "group": "Ana sayfa",
    "label": "Konum üst başlığı",
    "default": "Bizi bulun",
    "max": 100
  },
  "home.visit_title": {
    "group": "Ana sayfa",
    "label": "Konum başlığı",
    "default": "Balatçık, Çiğli",
    "max": 120
  },
  "home.visit_button": {
    "group": "Ana sayfa",
    "label": "Konum butonu",
    "default": "Konum ve saatler",
    "max": 50
  },
  "home.campaign_title": {
    "group": "Ana sayfa",
    "label": "Kampanya bölüm başlığı",
    "default": "Kahve + tatlı kampanyası",
    "max": 120
  },
  "home.hero_title": {
    "group": "Ana sayfa",
    "label": "Ana başlık",
    "default": "Kahve ve tatlı için küçük bir",
    "max": 120
  },
  "home.hero_emphasis": {
    "group": "Ana sayfa",
    "label": "Ana başlık vurgulu kısmı",
    "default": "masal dünyası",
    "max": 80
  },
  "home.instagram_button": {
    "group": "Ana sayfa",
    "label": "Instagram butonu",
    "default": "@bumbunnycoffee",
    "max": 50
  },
  "menu.label": {
    "group": "Menü",
    "label": "Üst başlık",
    "default": "QR Menü",
    "max": 100
  },
  "menu.title": {
    "group": "Menü",
    "label": "Sayfa başlığı",
    "default": "Kahveler, içecekler ve tatlılar",
    "max": 120
  },
  "menu.intro": {
    "group": "Menü",
    "label": "Menü açıklaması",
    "default": "Fiyatlar Türk lirasıdır. Bir kategori seçin veya ürün arayın.",
    "max": 400
  },
  "menu.search": {
    "group": "Menü",
    "label": "Arama kutusu yazısı",
    "default": "Menüde ara…",
    "max": 80
  },
  "menu.available": {
    "group": "Menü",
    "label": "Stok filtresi yazısı",
    "default": "Sadece mevcut ürünler",
    "max": 80
  },
  "menu.all": {
    "group": "Menü",
    "label": "Tüm kategoriler filtresi",
    "default": "Tümü",
    "max": 40
  },
  "menu.diet": {
    "group": "Menü",
    "label": "İçerik filtresi yazısı",
    "default": "Tüm içerikler",
    "max": 80
  },
  "venue.label": {
    "group": "Mekân",
    "label": "Üst başlık",
    "default": "Mekân",
    "max": 100
  },
  "venue.title": {
    "group": "Mekân",
    "label": "Sayfa başlığı",
    "default": "Taş kemerler, çeşme ve sıcak bir atmosfer",
    "max": 120
  },
  "venue.intro": {
    "group": "Mekân",
    "label": "Galeri açıklaması",
    "default": "Fotoğrafları büyütmek için dokunun.",
    "max": 400
  },
  "venue.event_title": {
    "group": "Mekân",
    "label": "Organizasyon başlığı",
    "default": "Birlikte kutlayalım",
    "max": 120
  },
  "venue.event_desc": {
    "group": "Mekân",
    "label": "Organizasyon açıklaması",
    "default": "Grup ziyaretleri ve özel günler için işletmeye talep bırakabilirsiniz.",
    "max": 400
  },
  "venue.event_button": {
    "group": "Mekân",
    "label": "Organizasyon butonu",
    "default": "Organizasyon talebi",
    "max": 50
  },
  "events.label": {
    "group": "Organizasyon",
    "label": "Üst başlık",
    "default": "Özel günler",
    "max": 100
  },
  "events.title": {
    "group": "Organizasyon",
    "label": "Sayfa başlığı",
    "default": "Birlikte güzel anılar biriktirelim",
    "max": 120
  },
  "events.intro": {
    "group": "Organizasyon",
    "label": "Organizasyon tanıtımı",
    "default": "Doğum günü, arkadaş buluşması veya başka bir grup organizasyonu planlıyorsanız bize ulaşabilirsiniz.",
    "max": 500
  },
  "events.contact_intro": {
    "group": "Organizasyon",
    "label": "İletişim açıklaması",
    "default": "Üyelik gerekmez. Talebinizi işletmemiz inceler ve verdiğiniz iletişim bilgileri üzerinden size geri dönüş yapar.",
    "max": 500
  },
  "events.form_title": {
    "group": "Organizasyon",
    "label": "Form başlığı",
    "default": "Organizasyon talebi",
    "max": 120
  },
  "events.submit": {
    "group": "Organizasyon",
    "label": "Gönderim butonu",
    "default": "Talep gönder",
    "max": 50
  },
  "events.purpose_placeholder": {
    "group": "Organizasyon",
    "label": "Amaç alanı örneği",
    "default": "Örn. doğum günü, mezuniyet, grup buluşması",
    "max": 120
  },
  "events.notes_placeholder": {
    "group": "Organizasyon",
    "label": "Not alanı örneği",
    "default": "Özel istekleriniz varsa yazabilirsiniz.",
    "max": 150
  },
  "events.field_contact_name": {
    "group": "Organizasyon",
    "label": "Ad soyad — form etiketi",
    "default": "Ad soyad",
    "max": 60
  },
  "events.field_purpose": {
    "group": "Organizasyon",
    "label": "Organizasyon amacı — form etiketi",
    "default": "Organizasyon amacı",
    "max": 60
  },
  "events.field_event_date": {
    "group": "Organizasyon",
    "label": "Tarih ve saat — form etiketi",
    "default": "Tarih ve saat",
    "max": 60
  },
  "events.field_party_size": {
    "group": "Organizasyon",
    "label": "Kişi sayısı — form etiketi",
    "default": "Kişi sayısı",
    "max": 60
  },
  "events.field_phone": {
    "group": "Organizasyon",
    "label": "Telefon — form etiketi",
    "default": "Telefon",
    "max": 60
  },
  "events.field_email": {
    "group": "Organizasyon",
    "label": "E-posta — form etiketi",
    "default": "E-posta",
    "max": 60
  },
  "events.field_message": {
    "group": "Organizasyon",
    "label": "Ek notlar — form etiketi",
    "default": "Ek notlar (isteğe bağlı)",
    "max": 60
  },
  "location.label": {
    "group": "Konum",
    "label": "Üst başlık",
    "default": "Konum ve saatler",
    "max": 100
  },
  "location.title": {
    "group": "Konum",
    "label": "Sayfa başlığı",
    "default": "Bize ulaşın",
    "max": 120
  },
  "location.google": {
    "group": "Konum",
    "label": "Google Maps butonu",
    "default": "Google Maps yol tarifi",
    "max": 60
  },
  "location.apple": {
    "group": "Konum",
    "label": "Apple Maps butonu",
    "default": "Apple Maps yol tarifi",
    "max": 60
  },
  "location.call": {
    "group": "Konum",
    "label": "Telefon butonu",
    "default": "Ara",
    "max": 40
  },
  "location.whatsapp": {
    "group": "Konum",
    "label": "WhatsApp butonu",
    "default": "WhatsApp",
    "max": 40
  },
  "location.instagram": {
    "group": "Konum",
    "label": "Instagram butonu",
    "default": "Instagram",
    "max": 40
  },
  "nav.home": {
    "group": "Üst ve alt menü",
    "label": "Ana sayfa menü adı",
    "default": "Ana Sayfa",
    "max": 30
  },
  "nav.menu": {
    "group": "Üst ve alt menü",
    "label": "Menü adı",
    "default": "Menü",
    "max": 30
  },
  "nav.venue": {
    "group": "Üst ve alt menü",
    "label": "Mekân menü adı",
    "default": "Mekân",
    "max": 30
  },
  "nav.events": {
    "group": "Üst ve alt menü",
    "label": "Organizasyon menü adı",
    "default": "Organizasyon",
    "max": 30
  },
  "nav.location": {
    "group": "Üst ve alt menü",
    "label": "Konum menü adı",
    "default": "Konum",
    "max": 30
  },
  "brand.name": {
    "group": "Üst ve alt menü",
    "label": "Üst menü marka yazısı",
    "default": "Bum Bunny",
    "max": 50
  },
  "footer.name": {
    "group": "Üst ve alt menü",
    "label": "Alt bölüm marka başlığı",
    "default": "Bum Bunny Coffee",
    "max": 100
  },
  "footer.about": {
    "group": "Üst ve alt menü",
    "label": "Alt bölüm tanıtım yazısı",
    "default": "Balatçık, İzmir’de taş kemerleri ve sıcak atmosferiyle bir konsept kafe.",
    "max": 500
  },
  "footer.coffee": {
    "group": "Üst ve alt menü",
    "label": "Alt bölüm kahve yazısı",
    "default": "Costa Coffee ile",
    "max": 100
  },
  "footer.visit": {
    "group": "Üst ve alt menü",
    "label": "Ziyaret başlığı",
    "default": "Ziyaret",
    "max": 80
  },
  "footer.map": {
    "group": "Üst ve alt menü",
    "label": "Yol tarifi butonu",
    "default": "Yol tarifi",
    "max": 50
  },
  "footer.follow": {
    "group": "Üst ve alt menü",
    "label": "Sosyal medya başlığı",
    "default": "Takip edin",
    "max": 80
  },
  "footer.instagram": {
    "group": "Üst ve alt menü",
    "label": "Instagram bağlantı yazısı",
    "default": "Instagram",
    "max": 50
  },
  "footer.event": {
    "group": "Üst ve alt menü",
    "label": "Organizasyon bağlantısı",
    "default": "Organizasyon talebi",
    "max": 50
  },
  "shared.whatsapp": {
    "group": "Üst ve alt menü",
    "label": "Sabit iletişim butonu",
    "default": "WhatsApp",
    "max": 40
  },
  "seo.home.title": {
    "group": "SEO ve paylaşım",
    "label": "Ana sayfa — sayfa başlığı",
    "default": "Bum Bunny Coffee · Balatçık, İzmir",
    "max": 120
  },
  "seo.home.desc": {
    "group": "SEO ve paylaşım",
    "label": "Ana sayfa — açıklama",
    "default": "Balatçık, Çiğli’de kahve, tatlı, güncel dijital menü ve özel günler için Bum Bunny Coffee.",
    "max": 300
  },
  "seo.menu.title": {
    "group": "SEO ve paylaşım",
    "label": "Menü — sayfa başlığı",
    "default": "Menü · Bum Bunny Coffee",
    "max": 120
  },
  "seo.menu.desc": {
    "group": "SEO ve paylaşım",
    "label": "Menü — açıklama",
    "default": "Bum Bunny Coffee güncel kahve, içecek ve tatlı menüsü; ürünleri, fiyatları ve kampanyaları keşfedin.",
    "max": 300
  },
  "seo.venue.title": {
    "group": "SEO ve paylaşım",
    "label": "Mekân — sayfa başlığı",
    "default": "Mekân · Bum Bunny Coffee",
    "max": 120
  },
  "seo.venue.desc": {
    "group": "SEO ve paylaşım",
    "label": "Mekân — açıklama",
    "default": "Bum Bunny Coffee’nin taş kemerleri, çeşmesi ve sıcak atmosferini fotoğraflarla keşfedin.",
    "max": 300
  },
  "seo.events.title": {
    "group": "SEO ve paylaşım",
    "label": "Organizasyon — sayfa başlığı",
    "default": "Organizasyon · Bum Bunny Coffee",
    "max": 120
  },
  "seo.events.desc": {
    "group": "SEO ve paylaşım",
    "label": "Organizasyon — açıklama",
    "default": "Doğum günü, grup buluşması ve özel günler için organizasyon talebi bırakın.",
    "max": 300
  },
  "seo.location.title": {
    "group": "SEO ve paylaşım",
    "label": "Konum — sayfa başlığı",
    "default": "Konum ve Saatler · Bum Bunny Coffee",
    "max": 120
  },
  "seo.location.desc": {
    "group": "SEO ve paylaşım",
    "label": "Konum — açıklama",
    "default": "Bum Bunny Coffee, Balatçık, Çiğli, İzmir. Adres, çalışma saatleri, iletişim ve yol tarifi.",
    "max": 300
  }
}
DEFAULTS['site_copy'] = {}

def validate_copy(data):
    if not isinstance(data, dict) or set(data) - set(COPY_FIELDS):
        raise ValueError('Bilinmeyen metin alanı.')
    result = {}
    for key, value in data.items():
        if not isinstance(value, str) or len(value) > COPY_FIELDS[key]['max'] or any(ord(c) < 32 and c not in '\n\t' for c in value):
            raise ValueError('Geçersiz metin: ' + COPY_FIELDS[key]['label'])
        value = value.strip()
        if value and value != COPY_FIELDS[key]['default']:
            result[key] = value
    return result

def render_copy(html, page, values):
    # Only explicitly marked text/placeholder nodes are editable; never render raw HTML.
    def node(match):
        key = match.group(3)
        if key not in values or key not in COPY_FIELDS:
            return match.group(0)
        return match.group(1) + escape(values[key]) + match.group(5)
    html = re.sub(r'(<([a-z0-9]+)\b[^>]*\bdata-copy="([a-z0-9_.]+)"[^>]*>)([^<]*)(</\2>)', node, html)
    def placeholder(match):
        key = match.group(2)
        if key not in values or key not in COPY_FIELDS:
            return match.group(0)
        return match.group(1) + escape(values[key], quote=True) + '"'
    html = re.sub(r'(data-copy-placeholder="([a-z0-9_.]+)" placeholder=")[^"]*"', placeholder, html)
    slug = {'index.html':'home', 'menu.html':'menu', 'venue.html':'venue', 'events.html':'events', 'location.html':'location'}.get(page)
    if slug:
        title = values.get('seo.' + slug + '.title')
        desc = values.get('seo.' + slug + '.desc')
        if title:
            html = re.sub(r'<title>[^<]*</title>', lambda m: '<title>' + escape(title) + '</title>', html, count=1)
        for attr, key, value in [('property','og:title',title),('name','description',desc),('property','og:description',desc)]:
            if value:
                prefix = '<meta ' + attr + '="' + key + '" content="'
                html = re.sub(re.escape(prefix) + r'[^"]*"', lambda m: prefix + escape(value, quote=True) + '"', html, count=1)
    return html

def validate_settings(data):
    # Existing installations lack site_images; preserve settings with default slots.
    if not isinstance(data, dict) or set(data) - set(DEFAULTS) or (set(DEFAULTS) - {'site_images', 'site_copy'}) - set(data):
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
    result.update(hours=dict(hours),events_enabled=data['events_enabled'],site_images=dict(images),site_copy=validate_copy(data.get('site_copy', {})))
    return result
