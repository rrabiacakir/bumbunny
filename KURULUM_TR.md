# Bum Bunny V3 — Windows kurulum ve test

## A. Yalnızca müşteri arayüzü

ZIP'i ayrı bir klasöre çıkart. Eski terminali Ctrl+C ile durdur. `START_PREVIEW.bat` dosyasını çalıştır. Tarayıcıda http://127.0.0.1:8000 aç. Organizasyon sayfası http://127.0.0.1:8000/organizasyon. Önizlemede veri kaydedilemez ve yönetici girişi yoktur.

## B. Gerçek yönetim paneli (yerel akademik demo)

Python 3.10+ ve MySQL Server 8 (Workbench tek başına sunucu değildir) gerekir. MySQL servisini başlat. Workbench'te MySQL yönetici hesabıyla bağlan; yeni, boş V3 veritabanı için şu komutları çalıştır. Örnek parola yerine kendi yeni veritabanı parolanı kullan. Bu parola yönetici paneli şifresinden farklıdır.

```sql
CREATE DATABASE IF NOT EXISTS bumbunny_v3 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'bumbunny_v3'@'localhost' IDENTIFIED BY 'KENDI_MYSQL_PAROLAN';
GRANT ALL PRIVILEGES ON bumbunny_v3.* TO 'bumbunny_v3'@'localhost';
```

Kullanıcı zaten varsa yeniden oluşturma; mevcut parolanı kullan veya MySQL yöneticisi ile değiştir. Projenin `bumbunny` klasöründe PowerShell aç:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe configure_local.py
.\.venv\Scripts\python.exe manage.py setup
.\.venv\Scripts\python.exe app.py
```

- `configure_local.py` MySQL şifreni sorar ve rastgele güvenlik anahtarıyla `.env` oluşturur. Mevcut `.env` dosyasını asla ezmez.
- `manage.py setup` tabloları, 92 ürün ve 350 TL kampanyayı oluşturur, ardından yönetici şifreni sorar. En az 10 karakter, en çok 72 UTF-8 bayt. Parola yazılırken ekranda görünmez. Kullanıcı adı `admin`.
- Kurulum sırasında hata alırsan sonraki komuta geçme. `py` yoksa Python kurulumunu kontrol et. `.env` veya parolaları GitHub'a yükleme veya paylaşma.
- Kurulumdan sonra müşteri sitesi: http://127.0.0.1:5000 — yönetici girişi: http://127.0.0.1:5000/admin/login. Panelden “Müşteri sitesini aç” bağlantısı ile yeni sekmeye geçebilirsin.
- Sonraki açılışlarda yalnızca `START_FULL.bat` çalıştır. Setup tekrar gerekmez. Sunucuyu Ctrl+C ile durdur.
- Bağlantıyı http://127.0.0.1:5000/api/health adresinden kontrol et (database: true beklenir).

## C. Organizasyon testi

1. Yönetici paneli → İşletme Ayarları → Organizasyon taleplerini kabul et → Kaydet.
2. Müşteri sitesini aç → Organizasyon. Üyelik yok. Sadece hayali test bilgilerini kullan. İleri bir tarih, kişi sayısı, organizasyon amacı, telefon ve e-posta gir.
3. Talep gönder. Başarı mesajı kesin rezervasyon onayı değildir.
4. Yönetici → Organizasyon Talepleri → Yenile. Yeni kayıt Bekliyor olarak görünmelidir. Telefon/e-posta bağlantısı müşteriye manuel dönüş içindir; test adresine gerçek ileti göndermene gerek yok.
5. Onaylandı/Reddedildi işaretle. Otomatik müşteri bildirimi gönderilmez. Sunucuyu yeniden başlat ve kaydın durduğunu kontrol et.
6. Çıkış yap; `/admin` adresi giriş ekranına yönlendirmeli. Gizli pencerede `/api/events` 401 vermeli. Müşteri navigasyonu ve alt bölümünde yönetici bağlantısı olmamalı.

## D. V2 MySQL kuruluysa

Yeni veritabanı açmak zorunda değilsin. Önce yedek al. V2 `.env` ayarlarını V3 `backend/.env` dosyasına güvenli şekilde kopyala (parolaları paylaşma); bağımlılıkları yükle. Yeni `EVENT_PRIVACY_URL` ayarı yerel demo için boş kalabilir. Şu komutu çalıştır:

```powershell
.\.venv\Scripts\python.exe manage.py init-db
```

Bu işlem `purpose` sütununu gerektiğinde ekler. Mevcut talepleri, kullanıcıları ve menüyü silmez; eski taleplerde amaç boş kalır. `setup`, `seed --force` veya `init-db --drop` çalıştırma. Ardından `app.py` çalıştır.

## E. Kafeye gerçek teslim öncesi

Bu paket yerel akademik demo için düzenlenmiştir; internet ortamına henüz kurulmadı. Gerçek müşterilerin iletişim verilerini toplamadan önce işletmenin KVKK aydınlatma metni (HTTPS linki `EVENT_PRIVACY_URL`), saklama/silme süreci, erişim yetkileri, kapasite, cevap verme sorumlusu, HTTPS, yedekleme ve gerçek MySQL entegrasyon testi tamamlanmalıdır. Canlıda `DEMO_MODE=false`, `COOKIE_SECURE=true`, gerçek `PUBLIC_BASE_URL` ve `EVENT_PRIVACY_URL` ayarlanmalıdır. E-posta şart değildir; işletme panelden gelen talepleri kontrol eder. İstenirse SMTP ve STAFF_EMAIL ile yalnızca işletmeye kişisel bilgi içermeyen yeni talep bildirimi gönderilir; teslimat doğrulanmalıdır. Gerçek kişisel veriyle demo yapma. Canlı sürüm için `DEPLOYMENT.md` rehberini kullan.
