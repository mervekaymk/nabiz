# Nabız

Trendyol ve Hepsiburada satıcılarının Türkçe ürün yorumlarını duygu ve konu bazında
sınıflandıran, olumsuz yorumlardaki ani artışı uyaran ve haftalık "bu hafta neyi
düzeltmeliyim" özeti üreten demo uygulama.

> **Durum:** Geliştiriliyor. Şu an veri yükleme ve kişisel veri maskeleme çalışıyor.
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

## Klasör yapısı

| Yol | İçerik |
|---|---|
| `app.py` | Ana sayfa ve menü |
| `pages/` | Pano, Ürün Detayı, Haftalık Özet, Ölçüm sayfaları |
| `nabiz/` | Bütün hesaplar: veri temizleme, analiz, uyarı, özet |
| `testler/` | Kontrol betikleri |
| `data/` | CSV ve JSON dosyaları (veritabanı yok) |
