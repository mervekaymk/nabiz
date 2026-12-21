"""Demo verisini üretir: data/demo_yorumlar.csv

ÖNEMLİ: Bu veri TEMSİLÎDİR, gerçek değildir. Ürünler, yorumlar, kullanıcı adları,
telefonlar ve e-postalar uydurmadır.

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m nabiz.demo_veri

Nasıl çalışır?
  1. PLAN tablosu, hangi üründe hangi tarihler arasında kaç yorum ve kaç şikâyet
     olacağını söyler. Demonun hikâyesi bu tablodadır.
  2. Yorum metinleri demo_cumleler.json içindeki cümle parçalarından kurulur.
  3. Rastgelelik tohumu sabittir; betik her çalıştığında aynı dosyayı üretir.
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

TOHUM = 2026
KLASOR = Path(__file__).resolve().parent
CIKTI = KLASOR.parent / "data" / "demo_yorumlar.csv"

GIYIM, EV = "Kadın Giyim", "Ev Tekstili"

# ürün adı -> (ürün kodu, kategori)
URUNLER = {
    "Saten Elbise Siyah": ("NBZ-001", GIYIM),
    "Pamuk Nevresim Takımı": ("NBZ-002", EV),
    "Keten Gömlek Beyaz": ("NBZ-003", GIYIM),
    "Yüksek Bel Spor Tayt": ("NBZ-004", GIYIM),
    "Örme Hırka": ("NBZ-005", GIYIM),
    "Kadife Yastık Kılıfı": ("NBZ-006", EV),
    "Basic Tişört": ("NBZ-007", GIYIM),
    "Pike Takımı": ("NBZ-008", EV),
}

# (ürün, başlangıç, bitiş, toplam yorum, {şikâyet konusu: adet})
# Şikâyet dışında kalan yorumlar olumlu ya da nötr olur.
PLAN = [
    # Hikâye 1: Saten elbisede beden şikâyeti son 14 günde %6'dan %29'a çıkıyor.
    ("Saten Elbise Siyah", "2026-11-02", "2026-11-13", 20, {"beden": 1, "kumas": 1}),
    ("Saten Elbise Siyah", "2026-11-14", "2026-12-13", 50, {"beden": 3, "kargo": 2}),
    ("Saten Elbise Siyah", "2026-12-14", "2026-12-20", 19, {"beden": 4}),
    ("Saten Elbise Siyah", "2026-12-21", "2026-12-27", 19, {"beden": 7}),
    # Hikâye 2: Nevresimde son 7 günde ezik ve yırtık paket şikâyeti artıyor.
    ("Pamuk Nevresim Takımı", "2026-11-02", "2026-12-20", 91, {"paket": 4, "kargo": 7}),
    ("Pamuk Nevresim Takımı", "2026-12-21", "2026-12-27", 22, {"paket": 7, "kargo": 2}),
    # Hikâye 3: Keten gömlek 23 Aralık'ta satışa çıkıyor; ilk 2 günde 4 renk şikâyeti.
    # Sonraki günlerde 2 tane daha geliyor, çünkü uyarı kuralı en az 5 yorum istiyor.
    ("Keten Gömlek Beyaz", "2026-12-23", "2026-12-24", 5, {"renk": 4}),
    ("Keten Gömlek Beyaz", "2026-12-25", "2026-12-27", 9, {"renk": 2}),
    # Hikâye 4: Taytın beden tablosu 1 Aralık'ta düzeltiliyor, şikâyet düşüyor.
    ("Yüksek Bel Spor Tayt", "2026-11-02", "2026-11-30", 52, {"beden": 18}),
    ("Yüksek Bel Spor Tayt", "2026-12-01", "2026-12-27", 52, {"beden": 3}),
    # Diğer ürünler: çoğunlukla olumlu, ara sıra şikâyet.
    ("Örme Hırka", "2026-11-02", "2026-12-20", 79, {"kumas": 4, "beden": 2, "renk": 1}),
    ("Örme Hırka", "2026-12-21", "2026-12-27", 11, {}),
    ("Kadife Yastık Kılıfı", "2026-11-02", "2026-12-20", 77, {"renk": 3, "fiyat": 2, "kumas": 1}),
    ("Kadife Yastık Kılıfı", "2026-12-21", "2026-12-27", 11, {}),
    ("Basic Tişört", "2026-11-02", "2026-12-20", 81, {"kumas": 4, "kargo": 2, "beden": 1}),
    ("Basic Tişört", "2026-12-21", "2026-12-27", 11, {}),
    ("Pike Takımı", "2026-11-02", "2026-12-20", 77, {"kumas": 3, "satici": 3, "kargo": 1}),
    ("Pike Takımı", "2026-12-21", "2026-12-27", 11, {}),
]

NOTR_ORANI = 0.10  # şikâyet dışı yorumların yaklaşık %10'u nötr
TEKRAR_SAYISI = 6  # tekrar elemeyi gösterebilmek için aynen kopyalanan yorum

# İnsanların sık yaptığı yazım hataları
YAZIM_HATALARI = {
    "çok": "cok",
    "güzel": "guzel",
    "değil": "degil",
    "teşekkür": "tesekkür",
    "herkese": "herkeze",
    "yalnız": "yanlız",
}
EMOJILER = {"olumlu": ["😍", "👍", "❤️", "🌸", "👏"], "nötr": ["🤷‍♀️", "🙂"], "olumsuz": ["😡", "😞", "👎", "😕"]}


torbalar = {}  # cümle listesi -> henüz kullanılmamış cümleler


def torbadan_cek(liste):
    """Listeden rastgele cümle çeker; bütün cümleler bitmeden aynısını tekrar vermez."""
    anahtar = tuple(liste)
    if not torbalar.get(anahtar):
        torbalar[anahtar] = random.sample(liste, len(liste))
    return torbalar[anahtar].pop()


def ilk_harfi_kucult(metin):
    """'İnce' -> 'ince'. Python'un lower() işlevi Türkçe İ ve I harflerinde yanılır."""
    ilk = metin[0].replace("İ", "i").replace("I", "ı").lower()
    return ilk + metin[1:]


def olumlu_metin(cumleler, urun):
    """1-3 olumlu cümleyi yan yana getirir: ürün + kargo/fiyat + genel."""
    parcalar = []
    if random.random() < 0.85:
        parcalar.append(torbadan_cek(cumleler["urun_olumlu"][urun]))
    if random.random() < 0.35:
        parcalar.append(torbadan_cek(cumleler["ortak_olumlu"]))
    if not parcalar or random.random() < 0.40:
        parcalar.append(torbadan_cek(cumleler["genel_olumlu"]))
    return " ".join(parcalar)


def notr_metin(cumleler, kategori):
    """Bir ya da iki nötr cümle seçer."""
    return " ".join(random.sample(cumleler["notr"][kategori], random.choice([1, 1, 2])))


def sikayet_metni(cumleler, urun, kategori, konu):
    """Şikâyet cümlesi kurar. Dönen ikinci değer, yorumun karışık olup olmadığıdır."""
    havuz = cumleler["sikayet"][konu]
    # Önce ürüne, sonra kategoriye özel cümle ara; yoksa genel listeyi kullan.
    secenekler = havuz.get(urun) or havuz.get(kategori) or havuz["diger"]
    metin = torbadan_cek(secenekler)

    # Bazı yorumlarda iki konu birden geçsin: "Kumaşı güzel ama kargo çok geç geldi."
    if konu in ("beden", "kargo", "paket") and random.random() < 0.25:
        baslangic = random.choice(cumleler["karisik_baslangic"][kategori])
        return f"{baslangic} ama {ilk_harfi_kucult(metin)}", True

    if random.random() < 0.35:
        metin += " " + torbadan_cek(cumleler["sikayet_kapanis"])
    return metin, False


def dogallastir(metin, duygu):
    """Yazım hatası, küçük harfle başlama, eksik nokta ve emoji ekler."""
    if random.random() < 0.20:
        for dogru, yanlis in YAZIM_HATALARI.items():
            metin = metin.replace(dogru, yanlis)
    if random.random() < 0.30:
        metin = ilk_harfi_kucult(metin)
    if random.random() < 0.35:
        metin = metin.rstrip(".")
    if random.random() < 0.18:
        metin += " " + random.choice(EMOJILER[duygu])
    return metin


def rastgele_tarih(baslangic, bitis):
    """İki tarih arasından (ikisi de dahil) bir gün seçer."""
    ilk, son = date.fromisoformat(baslangic), date.fromisoformat(bitis)
    return (ilk + timedelta(days=random.randint(0, (son - ilk).days))).isoformat()


def maskeli_ad():
    """Pazaryerlerindeki gibi maskeli ad üretir: 'A*** K***'."""
    harfler = "ABCÇDEFGHİKLMNOÖPRSŞTUÜVYZ"
    return f"{random.choice(harfler)}*** {random.choice(harfler)}***"


def yorum_uret(cumleler, urun, baslangic, bitis, konu, kullanilan):
    """Tek bir yorum satırı üretir. Aynı metin iki kez çıkarsa yeniden dener."""
    kategori = URUNLER[urun][1]
    if konu:
        duygu = "olumsuz"
    else:
        duygu = "nötr" if random.random() < NOTR_ORANI else "olumlu"

    while True:
        karisik = False
        if duygu == "olumsuz":
            metin, karisik = sikayet_metni(cumleler, urun, kategori, konu)
        elif duygu == "nötr":
            metin = notr_metin(cumleler, kategori)
        else:
            metin = olumlu_metin(cumleler, urun)
        metin = dogallastir(metin, duygu)
        if metin not in kullanilan:
            kullanilan.add(metin)
            break

    if duygu == "olumlu":
        puan = random.choice([5, 5, 5, 4])
    elif duygu == "nötr":
        puan = 3
    else:
        puan = random.choice([2, 3]) if karisik else random.choice([1, 1, 2])

    return {
        "urun": urun,
        "tarih": rastgele_tarih(baslangic, bitis),
        "puan": puan,
        "metin": metin,
        "sikayet": konu,
    }


def demo_verisi_uret():
    """PLAN tablosundaki bütün yorumları üretir.

    'sikayet' sütunu yalnızca hikâyeyi kontrol etmek içindir, dosyaya yazılmaz.
    """
    random.seed(TOHUM)
    torbalar.clear()
    cumleler = json.loads((KLASOR / "demo_cumleler.json").read_text(encoding="utf-8"))
    ozel_yorumlar = cumleler["iletisimli"]  # telefon ve e-posta içeren yorumlar
    satirlar, kullanilan = [], set()

    for urun, baslangic, bitis, toplam, sikayetler in PLAN:
        # Her yorumun şikâyet konusu; boş metin "şikâyet yok" demek.
        konular = [konu for konu, adet in sikayetler.items() for _ in range(adet)]
        konular += [""] * (toplam - len(konular))

        # Bu döneme düşen özel yorumlar plandaki sayının içinde kalsın.
        for ozel in ozel_yorumlar:
            if ozel["urun"] == urun and baslangic <= ozel["tarih"] <= bitis:
                satirlar.append(dict(ozel))
                konular.remove(ozel["sikayet"])

        for konu in konular:
            satirlar.append(yorum_uret(cumleler, urun, baslangic, bitis, konu, kullanilan))

    # Birkaç olumlu yorumu aynen kopyala; Adım 3'te bunlar elenecek.
    adaylar = [s for s in satirlar if s["urun"] in ("Basic Tişört", "Örme Hırka") and s["puan"] == 5]
    kopyalar = random.sample(adaylar, TEKRAR_SAYISI)
    for satir in satirlar:
        satir["kullanici_adi"] = maskeli_ad()
        satir["pazaryeri"] = random.choice(["Trendyol", "Trendyol", "Hepsiburada"])
    satirlar += [dict(kopya) for kopya in kopyalar]

    satirlar.sort(key=lambda satir: satir["tarih"])
    tablo = pd.DataFrame(satirlar)
    tablo["yorum_id"] = [f"Y{no:04d}" for no in range(1, len(tablo) + 1)]
    tablo["urun_id"] = tablo["urun"].map(lambda ad: URUNLER[ad][0])
    tablo["kategori"] = tablo["urun"].map(lambda ad: URUNLER[ad][1])
    tablo = tablo.rename(columns={"urun": "urun_adi", "metin": "yorum_metni"})
    return tablo[["yorum_id", "pazaryeri", "urun_id", "urun_adi", "kategori", "tarih",
                  "puan", "yorum_metni", "kullanici_adi", "sikayet"]]


if __name__ == "__main__":
    veri = demo_verisi_uret()
    CIKTI.parent.mkdir(exist_ok=True)
    # utf-8-sig: Excel'in Türkçe harfleri doğru göstermesi için
    veri.drop(columns="sikayet").to_csv(CIKTI, index=False, encoding="utf-8-sig")
    print(f"{len(veri)} yorum yazıldı ({TEKRAR_SAYISI} tanesi bilerek tekrar): {CIKTI}")
