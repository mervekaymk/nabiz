# Nabız

Trendyol ve Hepsiburada satıcılarının Türkçe ürün yorumlarını duygu ve konu bazında
sınıflandıran, olumsuz yorumlardaki ani artışı uyaran ve haftalık "bu hafta neyi
düzeltmeliyim" özeti üreten demo uygulama.

> Demo verileri temsilîdir, gerçek ürün ya da kişilere ait değildir.

BİL 4009 Girişimcilik Odaklı İş Planı dersi için hazırlandı.

## Neler yapıyor?

- **Ana Sayfa:** Demo verisi, CSV/Excel dosyası ya da Trendyol ürün linkinden yorum alır; telefon ve
  e-postaları maskeler, yorumları analiz eder.
- **Pano:** Ani artış uyarıları, ürün × konu ısı haritası, haftalık grafik ve filtreler.
- **Ürün Detayı:** Konulara göre dağılım, kaynak yorumlar ve "Sınıflandırma yanlış" düzeltmesi.
- **Haftalık Özet:** En önemli 5 bulgu, öneriler, "Yapıldı" takibi, etki grafiği ve indirilebilir e-posta.
- **Ölçüm:** Hedefler ve gerçek sonuçlar yan yana.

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
uydurmadır. Ana sayfadaki "Örnek mağazayı aç" (başka veri açıkken soldaki "Örnek mağazaya dön") her şeyi
başlangıç hâline getirir. Aynı dosya her zaman şu komutla yeniden üretilir:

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

"Ürün linki" sekmesine ürün sayfasının adresi yapıştırılır; toplanan yorumlar hemen analiz edilir
ve yalnızca o ürün açılır. Teknik bir denemedir:
yalnızca herkese açık yorum sayfasında hazır gelen fotoğraflı yorumlar okunur (ürün başına
en fazla 30), robots.txt'e uyulur, istekler arasında en az 2 saniye beklenir, kullanıcı adı
alınmaz. Toplanan gerçek yorumlar bu depoya yüklenmez.

## Analiz ve modeller

- **Duygu:** BERTurk (`dbmdz/bert-base-turkish-cased`), TRSAv1 veri setiyle
  (`maydogan/Turkish_SentimentAnalysis_TRSAv1`, 150 bin yorum) ince ayarlandı. Model dosyası büyük
  olduğu için depoda yoktur; şu komut üretir (yaklaşık 450 MB iner; RTX 3050 ile 22 dakika sürdü):

```powershell
.venv\Scripts\python -m olcum.ince_ayar
```

- `models/berturk-nabiz` yoksa hazır model kullanılır:
  `incidelen/bert-base-multilingual-turkish-sentiment-analysis-cased` (yaklaşık 700 MB iner).
- **Konu:** `nabiz/konu_sozlugu.json` içindeki kelimeler. Sonu `*` olan kelime ek alabilir.
- **İsteğe bağlı:** `ANTHROPIC_API_KEY` tanımlıysa özet cümleleri Claude'a daha doğal yazdırılabilir.
  Yoksa şablon cümleler kullanılır.

## Ölçüm sonuçları

| Ölçüt | Hedef | Sonuç |
|---|---|---|
| Duygu, makro F1 (14.089 ayrılmış yorum) | ≥ 0,80 | **0,83** |
| Konu, makro F1 (elle işaretlenmiş 100 yorum, 6 konu) | ≥ 0,70 | **0,77** (ilk ölçüm: 0,49) |
| 5.000 yorumun süresi (RTX 3050 Laptop) | < 2 dakika | **15,2 saniye** |

Aynı test kümesinde hazır modelin puanı 0,86; ancak o da TRSAv1 ile eğitildiği için bu
yorumları önceden görmüş olabilir.

**Giyimdeki fark:** TRSAv1 ağırlıkla kozmetik yorumudur ve içindeki giyim yorumlarının neredeyse
tamamı olumsuzdur. Hazır model bu yüzden "Kumaşı çok güzel, bayıldım" cümlesine olumsuz diyor.
Eğitim verisini dengeleyerek temsilî demo yorumlarındaki makro F1'i 0,53'ten 0,75'e çıkardık.

```powershell
.venv\Scripts\python -m olcum.olc
```

Konu ölçümü için önce işaretlenecek 100 yorumluk Excel dosyası üretilir
(`olcum/konu_etiketleme.xlsx`, sonraki turlarda `_2`, `_3`), elle doldurulur, sonra yalnızca
konu ölçülür. Ölçülen yorumlarla yeniden ölçüm yapılmaz:

```powershell
.venv\Scripts\python -m olcum.etiketle
.venv\Scripts\python -m olcum.olc --konu
```

Konu ölçümü iki kez yapıldı. İlkinde hedef tutmadı (0,49). Ardından kelime listesi, eğitim
bölümündeki yorumlara bakılarak genişletildi ("elime çok hızlı ulaştı", "iç gösteriyor" gibi
anlatımlar) ve ilk ölçümde kullanılmamış 100 yorumla yeniden ölçüldü:

| Konu | 1. ölçüm | 2. ölçüm | 2. ölçümde geçtiği yorum |
|---|---|---|---|
| beden-kalıp | 0,73 | 0,89 | 43 |
| kumaş-kalite | 0,79 | 0,81 | 57 |
| renk-görünüm | 0,51 | 0,59 | 46 |
| paketleme | 0,30 | 0,67 | 7 |
| kargo-teslimat | 0,40 | 0,77 | 15 |
| fiyat-değer | 0,73 | 0,90 | 14 |
| satıcı iletişimi | 0,00 | ölçülemedi | 0 |
| **Ortalama** | **0,49** | **0,77** | |

- **İki ortalama birebir kıyaslanamaz:** Satıcı iletişimi ikinci ölçümde hiç geçmedi ve ortalamaya
  girmedi. Aynı 6 konuyla bakınca puan 0,58'den 0,77'ye çıktı.
- Liste bir konuyu bulduğunda çoğunlukla haklıdır (139 bulgunun 125'i doğru), ama işaretlenen
  182 konunun 57'sini kaçırır. Kaçanların 25'i renk-görünümdedir.
- 100 yorum küçük bir kümedir: yorumlar yeniden örneklenince puan %95 olasılıkla 0,69 ile 0,83
  arasında çıkıyor.

## Kontroller

```powershell
foreach ($t in "analiz","demo_veri","geri_bildirim","maskeleme","ozet","toplayici","uyari") { .venv\Scripts\python -m testler.test_$t }
```

## Klasör yapısı

| Yol | İçerik |
|---|---|
| `app.py` | Ana sayfa ve menü |
| `sayfalar/` | Pano, Ürün Detayı, Haftalık Özet, Ölçüm sayfaları |
| `nabiz/` | Bütün hesaplar: veri temizleme, analiz, uyarı, özet |
| `olcum/` | İnce ayar, ölçüm betiği ve sonuçlar |
| `testler/` | Kontrol betikleri |
| `data/` | CSV ve JSON dosyaları (veritabanı yok) |
