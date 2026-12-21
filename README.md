# Nabız

Trendyol ve Hepsiburada satıcılarının Türkçe ürün yorumlarını duygu ve konu bazında
sınıflandıran, olumsuz yorumlardaki ani artışı uyaran ve haftalık "bu hafta neyi
düzeltmeliyim" özeti üreten demo uygulama.

> **Durum:** Geliştiriliyor. Şu an veri yükleme, linkten toplama, maskeleme ve analiz çalışıyor.
> Demo verileri temsilîdir, gerçek ürün ya da kişilere ait değildir.

BİL 4009 Girişimcilik Odaklı İş Planı dersi için hazırlanmaktadır.

## Kurulum (Windows, bir kez)

Python 3.12 gerekir. Komutlar proje klasöründe, PowerShell'de çalıştırılır.

```powershell
py -3.12 -m venv .venv
```

NVIDIA ekran kartı varsa önce CUDA destekli torch kurulur (yaklaşık 2–3 GB iner):

```powershell
.venv\Scripts\python -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cu130
```

Sonra diğer paketler kurulur. Ekran kartı yoksa yalnızca bu komut yeterlidir:

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

## Çalıştırma

```powershell
.venv\Scripts\python -m streamlit run app.py
```

Tarayıcıda http://localhost:8501 açılır. İlk açılışta terminal e-posta sorarsa boş
bırakıp Enter'a basın. Kapatmak için terminalde `Ctrl + C`.

## Demo verisi

`data/demo_yorumlar.csv` temsilîdir: ürünler, yorumlar, adlar, telefonlar ve e-postalar
uydurmadır. Aynı dosya her zaman şu komutla yeniden üretilir:

```powershell
.venv\Scripts\python -m nabiz.demo_veri
```

Verinin planlanan hikâyeyi taşıdığını kontrol etmek için:

```powershell
.venv\Scripts\python -m testler.test_demo_veri
```

## Kendi dosyanı yükleme

CSV ya da Excel (.xlsx) dosyasında yorum metni, tarih, puan (1-5) ve ürün adı sütunları
olmalı; sütun adları farklıysa sayfada eşleştirilir. Kullanıcı adları kaydedilmez,
yorumdaki telefon ve e-postalar `[TELEFON]` ve `[E-POSTA]` olur. Kontrol etmek için:

```powershell
.venv\Scripts\python -m testler.test_maskeleme
```

## Trendyol linkinden toplama

"Linkten topla" sekmesine ürün sayfasının adresi yapıştırılır. Teknik bir denemedir:
yalnızca herkese açık yorum sayfasında hazır gelen fotoğraflı yorumlar okunur (ürün başına
en fazla 30), robots.txt'e uyulur, istekler arasında en az 2 saniye beklenir, kullanıcı adı
alınmaz. Toplanan gerçek yorumlar bu depoya yüklenmez.

## Analiz

- **Duygu:** `incidelen/bert-base-multilingual-turkish-sentiment-analysis-cased` (ilk
  çalıştırmada yaklaşık 700 MB iner). Bu model giyim yorumlarında henüz güvenilir değildir;
  kendi ince ayarlı modelimiz hazırlanıyor.
- **Konu:** `nabiz/konu_sozlugu.json` içindeki kelimeler. Sonu `*` olan kelime ek alabilir.

## Klasör yapısı

| Yol | İçerik |
|---|---|
| `app.py` | Ana sayfa ve menü |
| `sayfalar/` | Pano, Ürün Detayı, Haftalık Özet, Ölçüm sayfaları |
| `nabiz/` | Bütün hesaplar: veri temizleme, analiz, uyarı, özet |
| `testler/` | Kontrol betikleri |
| `data/` | CSV ve JSON dosyaları (veritabanı yok) |
