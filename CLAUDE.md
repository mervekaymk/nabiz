# Nabız

Trendyol ve Hepsiburada satıcılarının Türkçe ürün yorumlarını duygu ve konu bazında sınıflandıran, olumsuz yorumlardaki ani artışı uyaran ve haftalık "bu hafta neyi düzeltmeliyim" özeti üreten demo uygulama.

- **Amaç:** BİL 4009 Girişimcilik Odaklı İş Planı dersi sunumu, 31 Aralık 2026. Yaklaşık 3 dakikalık canlı demo.
- **Teslim:** Uygulama 24 Aralık 2026 akşamı bitmiş olmalı.
- **Kaynaklar:** Adımların ayrıntısı `Nabız demo Claude Code geliştirme planı.pdf`, ürünün gerekçesi vize iş planında (`BIL4009_Vize_IsPlani_...pdf`, Bölüm 2 ve 3). İkisi de klasörde durur, git'e girmez. Sunum `Nabiz_Sunum_v5_sade.pptx` da öyle (17 slayt + 9 ek slayt); hocanın Hafta 5 şablonunu izler ve sonuçları `olcum/sonuc.json` ile aynıdır.
- **Değer önermesi:** "Pazaryeri satıcıları için, binlerce müşteri yorumunu her pazartesi tek sayfalık bir yapılacaklar listesine çeviriyoruz."
- **Persona:** Elif, 34, İzmir; kadın giyim satıyor, 140 ürün, ayda 400–600 yeni yorum. Yorumları telefondan okuyor. Temsilîdir.

## Değişmez kurallar

1. **Tek uygulama:** Python + Streamlit, Windows'ta çalışır. FastAPI, Next.js ya da başka bir ön yüz ekleme.
2. **Arayüz tamamen Türkçe:** Düğmeler, hata mesajları, boş durumlar ve grafik eksenleri dahil.
3. **Veritabanı yok:** Veri pandas ile `data/` altında CSV ve JSON olarak durur.
4. **Kişisel veri:** Kullanıcı adı hiçbir çıktı dosyasına yazılmaz. Yorum içindeki telefon `[TELEFON]`, e-posta `[E-POSTA]` olur. Temizleme, veri `data/yorumlar.csv` ya da `data/toplanan/` altına yazılmadan önce yapılır.
5. **Sayıları yalnızca kod hesaplar:** Şablon ya da dil modeli sayı üretmez, değiştirmez, yuvarlamaz. Özetteki sayı panodaki sayıyla aynı fonksiyondan gelir.
6. **Kod sunumda anlatılabilir olmalı:** Kısa fonksiyonlar, Türkçe adlar, "neden"i açıklayan Türkçe yorum satırları. Gereksiz sınıf, soyutlama ya da paket ekleme.
7. **Ölçüm sonuçları gerçektir:** Hedef tutmasa da çıkan sonuç yazılır. Ölçülmeyen değer için "ölçülecek" yazılır.
8. **Demo verisi temsilîdir** ve her sayfada "Veriler temsilîdir" notu görünür.
9. **Her bulgu kaynağını gösterir:** Özet cümlesinin altında dayandığı yorumlar görünür.
10. **Nabız'ın yapmadıkları:** Sahte yorum üretmez, yorum gizlemez ya da silmez, müşteriye otomatik yanıt göndermez. Karar satıcınındır.

## Klasör yapısı

```
nabiz/
├── .streamlit/config.toml    Streamlit ayarları
├── app.py                    Ana sayfa: ürün linki, örnek mağaza ya da dosya; tek düğmeyle açar ve analiz eder
├── sayfalar/                Adı bilerek "pages" değil: Streamlit o adla kendi menüsünü gösterir
│   ├── 1_Pano.py             Uyarı şeridi, 4 kutu, ısı haritası, haftalık grafik, yorum listesi
│   ├── 2_Urun_Detayi.py      Konu dağılımı, kaynak yorumlar, "Sınıflandırma yanlış"
│   ├── 3_Haftalik_Ozet.py    5 bulgu, aksiyonlar, etki grafiği, e-posta önizlemesi
│   └── 4_Olcum.py            Hedef ve gerçek sonuç yan yana
├── nabiz/                    Hesaplama paketi (Streamlit kodu içermez)
│   ├── veri.py               Yükleme, sütun eşleştirme, maskeleme, tekrar eleme
│   ├── demo_veri.py          Sabit tohumlu temsilî veri üreticisi (hikâye PLAN tablosunda)
│   ├── demo_cumleler.json    Demo yorumlarının cümle parçaları
│   ├── toplayici.py          Trendyol linkinden yorum toplama
│   ├── analiz.py             Duygu modeli + konu sözlüğü
│   ├── hesap.py              Bütün ekranların ortak sayıları (oran, dönem, haftalık seri)
│   ├── uyari.py              Ani artış kuralı
│   ├── geri_bildirim.py      "Sınıflandırma yanlış" düzeltmeleri
│   ├── ozet.py               Bulgu puanlama ve şablon cümleler
│   ├── aksiyon.py            "Yapıldı" kayıtları ve etki hesabı
│   ├── dil_modeli.py         İsteğe bağlı: cümleleri Claude'a yazdırma
│   ├── konu_sozlugu.json     7 konu için anahtar kelimeler
│   └── aksiyonlar.json       Konu → önerilen aksiyon
├── olcum/
│   ├── ince_ayar.py          BERTurk ince ayarı
│   ├── olc.py                Duygu, konu ve hız ölçümü (sonuc.json'ı yazar)
│   ├── test.csv              Eğitimde kullanılmayan test kümesi (git'e girmez)
│   ├── etiketle.py           Elle işaretlenecek 100 yorumluk Excel dosyasını hazırlar
│   ├── konu_etiketleme*.xlsx Elle işaretlenen konular, her tur ayrı dosya (git'e girmez)
│   └── sonuc.json            Ölçüm sonuçları
├── testler/
│   ├── test_analiz.py        Konu bulma ve yorum bölme testi
│   ├── test_demo_veri.py     Demo verisi planlanan hikâyeyi taşıyor mu?
│   ├── test_geri_bildirim.py Düzeltme modelin yerine geçiyor mu?
│   ├── test_maskeleme.py     Telefon ve e-posta maskeleme testi
│   ├── test_ozet.py          Bulgu, cümle, aksiyon ve etki testi
│   ├── test_toplayici.py     Toplayıcının internetsiz testi
│   └── test_uyari.py         Oran hesabı ve uyarı kuralı testi
├── gorsel/logo.svg           Kenar çubuğundaki logo
├── data/
│   ├── demo_yorumlar.csv     Üretilen temsilî veri
│   ├── yorumlar.csv          Temizlenmiş, maskelenmiş yorumlar
│   ├── analiz.csv            Duygu ve konu sonuçları
│   ├── geri_bildirim.csv     Kullanıcı düzeltmeleri
│   ├── aksiyon_gecmisi.json  "Yapıldı" işaretleri
│   └── toplanan/             Trendyol önbelleği (tarihli CSV)
├── models/berturk-nabiz/     İnce ayarlı model (git'e girmez)
├── requirements.txt
├── README.md
└── CLAUDE.md
```

Sayfalar yalnızca gösterir; hesap `nabiz/` paketinde yapılır.

**Veri akışı:** CSV/Excel, demo verisi ya da Trendyol linki → `veri.py` (maskele, tekrarı ele) → `yorumlar.csv` → `analiz.py` → `analiz.csv` → pano, uyarı, ürün detayı, haftalık özet.

## Alan kuralları

**Duygu:** olumlu / olumsuz / nötr. `models/berturk-nabiz` varsa o kullanılır (temel model `dbmdz/bert-base-turkish-cased`, veri `maydogan/Turkish_SentimentAnalysis_TRSAv1`). Yoksa hazır model: `incidelen/bert-base-multilingual-turkish-sentiment-analysis-cased`. TRSAv1 ağırlıkla kozmetiktir ve giyim yorumlarının neredeyse tamamı olumsuzdur (6.406'nın 6.372'si); bu yüzden `ince_ayar.py` olumlu ve nötr yorumları "giydirir", olumsuz giyim yorumlarını azaltır. Demo cümleleri eğitime asla girmez. Sonuç: test makro F1 0,83 (hazır 0,86, testi görmüş olabilir), demo 0,75 (hazır 0,53). CUDA varsa ekran kartı, yoksa işlemci. Grup 32, en fazla 128 token.

**Karışık yorumlar:** Yorum cümle sonlarından ve "ama / fakat / ancak / lakin" bağlaçlarından bölünür; bir konu yalnızca kendi parçası olumsuzsa `olumsuz_konular` sütununa girer. Yorumun geneli olumluysa hiçbir konu şikâyet sayılmaz (demo verisinde yanlış olumsuz konuyu 142'den 79'a indirdi). Olumsuz oran bu sütundan hesaplanır.

**Analiz önbelleği:** `analiz.csv` içindeki `surum`, model, eğitim zamanı, sözlük ve `KURAL` sayısından üretilir; biri değişince yorumlar yeniden analiz edilir. Başka veri açılınca eski sonuçlar dosyada kalır; örnek mağazaya dönmek yeniden analiz istemez. `USE_HUB_KERNELS=NO` kalmalı: transformers aksi hâlde internetten kod indirir.

**Konu (7):** beden-kalıp, kumaş-kalite, renk-görünüm, paketleme, kargo-teslimat, fiyat-değer, satıcı iletişimi. Sözlükle bulunur; bir yorum birden fazla konuya girebilir, hiçbirine girmezse "diğer". Eşleşen kelime saklanır. Küçük harfe çevirmeden önce `İ→i`, `I→ı` dönüşümü yapılır; düz `lower()` Türkçede yanlış sonuç verir.

**Olumsuz oran (her yerde aynı tanım):** Ürünün o dönemde o konuda olumsuz olan yorum sayısı / ürünün o dönemdeki tüm yorum sayısı. Örnek: 38 yorumun 11'i → %29.

**Uyarı:** Son 7 günün olumsuz oranı, önceki 30 günün oranının 2 katını geçerse ve son 7 günde o konuda en az 5 yorum varsa. Geçmişi 30 günden kısa üründe karşılaştırma değeri, tüm ürünlerin o konudaki ortalamasıdır.

**Haftalık özet:** En önemli 5 bulgu. Seçilen haftanın sonundaki son 14 gün, ondan önceki 30 günle karşılaştırılır (iş planındaki "son 14 gündeki 38 yorumun 11'i, önceki ay %6" cümlesiyle aynı dönem). Puan = olumsuz yorum sayısı × (yeni oran / önceki oran), en az 3 şikâyet. Kat en fazla 3 sayılır; yoksa önceki oranı çok küçük olan az şikâyetli konu öne geçiyordu. Önceki oran 0 ise 1 şikâyet varmış gibi hesaplanır. Uyarı ve özet aynı fonksiyonu kullanır: `hesap.karsilastir`.

**Aksiyon ve etki:** "Yapıldı" tarihi verideki "bugün"dür. Etkide "sonra" dönemi aksiyonun ertesi günü başlar. Demo verisi yüklenince geçmiş, taytın 1 Aralık 2026 tarihli hazır kaydına döner.

**Yorum kimliği:** `yorum_id` = ürün + tarih + maskelenmiş metnin özeti; dosyadaki kimlik kullanılmaz. Tekrar eleme ve "yeniden analiz etme" kontrolü buna dayanır. Yeni yükleme `yorumlar.csv`'nin yerine geçer.

**Demo verisi:** 2 Kasım - 27 Aralık 2026, 703 yorum; 6'sı tekrar elemeyi göstermek için bilerek kopyalanmıştır. Tekrar = aynı ürün + tarih + metin. Uyarı kuralı gerçek etiketlerle tam 3 uyarı verir: saten × beden, nevresim × paketleme, keten gömlek × renk (ilk 2 günde 4, 27 Aralık'a kadar 6 şikâyet).

**Düzeltmeler:** `geri_bildirim.csv` kaydı varsa her ekranda ve hesapta model sonucunun yerine geçer.

**"Bugün":** Bilgisayarın tarihi değil, verideki en son yorum tarihidir. Böylece "son 7 gün" hesabı sunum günü de aynı sonucu verir.

**Trendyol toplama:** Yalnızca `/yorumlar` sayfasının içindeki hazır JSON okunur: ürün başına en fazla 30 fotoğraflı yorum. robots.txt'e uyulur; `apigw.trendyol.com` (kalan yorumlar) ve mağaza ürün listesi (`?sst=`) otomatik erişime kapalı olduğu için kullanılmaz. Mağaza linki yerine birden fazla ürün linki yapıştırılır (en fazla 20). İstekler arası en az 2 saniye; kullanıcı adı okunmaz; varsayılan olarak yalnızca linkteki satıcının yorumları alınır. Site engellerse engeli aşmaya çalışma: Türkçe mesaj göster, aynı ürün daha önce toplandıysa "Bu ürünün daha önce toplanan yorumlarını aç" düğmesi önbelleği (`data/toplanan/`) açar. Yalnızca linkteki ürünler açılır, eski toplamalar karışmaz. İş planındaki gerçek ürün yalnızca satıcının kendi ürünlerini toplar; demodaki kullanım teknik denemedir.

**Dil modeli API'si:** İsteğe bağlı. `ANTHROPIC_API_KEY` yoksa şablon kullanılır ve uygulama eksiksiz çalışır. API'ye yalnızca maskelenmiş yorum ve hesaplanmış sayı gider.

**Ölçüm hedefleri:** Duygu makro F1 ≥ 0,80; konu F1 ≥ 0,70; 5.000 yorum < 2 dakika. Hız, birbirinden farklı 5.000 yorumla ölçülür: aynı metin bir kez analiz edildiği için tekrarlı veri süreyi kısa gösterir. Konu ölçümü `olcum/konu_etiketleme.xlsx` işaretlenince `python -m olcum.olc --konu` ile yapılır. 100 yorum test.csv'den rastgele seçilir (60 giyim, 40 sipariş süreci); sözlüğün bulduğu konular dosyada gösterilmez ve sözlük bu yorumlara bakılarak düzeltilmez.

## Kapsam dışı (slaytta "sonraki sürüm")

Hepsiburada linkinden toplama, e-posta ve telefon bildirimi, otomatik pazartesi e-postası. Hepsiburada yorumları demo verisi ve CSV/Excel ile gelir.

## Ortam

- Bilgisayardaki varsayılan Python 3.14. Plan 3.10–3.12 istiyor; sanal ortam kurulu olan 3.12 ile açılır: `py -3.12 -m venv .venv`
- Ekran kartı: RTX 3050 Laptop, 4 GB. İnce ayarda fp16 ve küçük grup gerekir.
- Çalıştırma (kurulumdan sonra): `.venv\Scripts\python -m streamlit run app.py`
- CSV dosyaları `utf-8-sig` ile yazılır; Excel Türkçe karakterleri böyle doğru açar.

## Çalışma biçimi

- Plandaki adımlar sırayla yapılır; bir adım kontrol edilmeden sonrakine geçilmez.
- Her adımın sonunda uygulama gerçekten çalıştırılır ve plandaki "Bitince kontrol et" maddesine bakılır.
- Her adım kontrol edilip bitince commit atılır ve GitHub'a push yapılır (`origin/main`). Mesajlar Türkçedir.
- Depo herkese açıktır: her commit'ten önce kişisel bilgi, anahtar, toplanan gerçek yorum ve büyük dosya olmadığına bakılır. Commit'lerde GitHub'ın gizli (noreply) e-postası kullanılır.
- Büyük indirmeler (model, veri seti) ve uzun işler (eğitim) başlamadan önce kullanıcıya söylenir.

| Gün | Adımlar |
|---|---|
| 21 Aralık | 0 tanıtım, 1 iskelet, 2 demo verisi |
| 22 Aralık | 3 yükleme ve maskeleme, 3b Trendyol, 4 analiz; gece 4b ince ayar |
| 23 Aralık | 5 pano, 6 uyarı ve ürün detayı |
| 24 Aralık | 7 haftalık özet ve etki, 8 ölçüm, 9 cilalama |

## Açık noktalar

- **Konu ölçümü (21 Aralık 2026):** 1. tur 0,49 (hedef 0,70 tutmadı), sözlük eğitim yorumlarıyla genişletildi, 2. tur başka 100 yorumda 0,77. 2. turda satıcı iletişimi hiç geçmediği için ortalama 6 konuludur; aynı 6 konuda 0,58 → 0,77. En zayıf konu renk-görünüm (0,59). İki sonuç da gösterilir, işaretli yorumlara göre ayar yapılmaz.
- İş planı 300 işaretli yorum diyor; sunumda "100 yorumluk iki ölçüm" denir.
