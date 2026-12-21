"""Duygu, konu ve hız ölçümlerini yapar; sonuçları olcum/sonuc.json'a yazar.

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m olcum.olc
Önce olcum.ince_ayar çalışmış olmalı (test.csv'yi o ayırır).
"""

import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import torch
from sklearn.metrics import confusion_matrix, f1_score

from nabiz import analiz, hesap, veri
from nabiz.demo_veri import demo_verisi_uret

KLASOR = Path(__file__).resolve().parent
TEST_DOSYASI = KLASOR / "test.csv"
KONU_DOSYASI = KLASOR / "konu_etiketli.csv"
SONUC_DOSYASI = KLASOR / "sonuc.json"
DUYGULAR = ["olumsuz", "nötr", "olumlu"]
HIZ_YORUMU = 5000

# Yanlılık testi: aynı kalıp cümleler, eğitimde değiştirme listesinde olmayan ürün kelimeleriyle.
# Model yalnızca kelimeye bakıp "olumsuz" diyorsa burada ortaya çıkar.
YANLILIK_KELIMELERI = ["Yeleği", "Havlu", "Ceket", "Şort", "Battaniye", "Paçası",
                       "Cebi", "Kapüşonu", "Palto", "Perde", "Çorap", "Masa örtüsü"]
YANLILIK_CUMLELERI = [
    ("olumlu", "çok güzel, bayıldım"), ("olumlu", "harika, çok beğendim"),
    ("olumlu", "gayet kaliteli"), ("olumlu", "tam istediğim gibi"),
    ("nötr", "idare eder"), ("nötr", "ortalama, ne iyi ne kötü"),
    ("olumsuz", "berbat, beğenmedim"), ("olumsuz", "çok kötü çıktı"), ("olumsuz", "hayal kırıklığı, iade ettim"),
]


def modeller():
    """Ölçülecek modeller: kendi modelimiz (varsa) ve hazır model."""
    liste = [("Hazır model", analiz.HAZIR_MODEL)]
    if analiz.INCE_AYARLI_MODEL.exists():
        liste.insert(0, ("BERTurk (bizim ince ayarımız)", str(analiz.INCE_AYARLI_MODEL)))
    return liste


def duygu_puanla(gercek, metinler, model):
    """Makro F1, sınıf bazında F1 ve karışıklık matrisi."""
    tahmin = [duygu for duygu, _ in analiz.duygu_bul(metinler, ad=model)]
    siniflar = f1_score(gercek, tahmin, labels=DUYGULAR, average=None)
    return {
        "makro_f1": round(float(siniflar.mean()), 4),
        "sinif_f1": {duygu: round(float(puan), 4) for duygu, puan in zip(DUYGULAR, siniflar)},
        "matris": confusion_matrix(gercek, tahmin, labels=DUYGULAR).tolist(),
    }


def demo_etiketleri():
    """Demo yorumları ve üretilirken verilen gerçek duyguları (şikâyet varsa olumsuz, 3 yıldız nötr)."""
    demo = demo_verisi_uret().drop_duplicates("yorum_metni")
    metinler = [veri.kisisel_veriyi_maskele(metin)[0] for metin in demo["yorum_metni"]]
    gercek = ["olumsuz" if sikayet else ("nötr" if puan == 3 else "olumlu")
              for sikayet, puan in zip(demo["sikayet"], demo["puan"])]
    return gercek, metinler


def hiz_olc(metinler):
    """Modelin yüklenmesi dahil, birbirinden farklı yorumların tam analiz süresi (duygu + konu)."""
    analiz.modeli_yukle.cache_clear()
    baslangic = time.perf_counter()
    analiz.yorumlari_coz(metinler)
    return {"yorum": len(metinler), "saniye": round(time.perf_counter() - baslangic, 1),
            "cihaz": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "İşlemci"}


def konu_olc(dosya=KONU_DOSYASI):
    """Elle etiketli küme varsa konu bazında F1; yoksa None. Sütunlar: yorum_metni, dogru_konular (a|b)."""
    if not dosya.exists():
        return None
    tablo = pd.read_csv(dosya, keep_default_na=False)
    tablo = tablo[tablo["dogru_konular"].str.strip() != ""]  # henüz etiketlenmemiş satırlar sayılmaz
    if tablo.empty:
        return None
    gercek = [{konu.strip() for konu in metin.split("|")} for metin in tablo["dogru_konular"]]
    bulunan = [set(analiz.konu_bul(metin)) for metin in tablo["yorum_metni"]]
    konu_f1 = {}
    for konu in hesap.KONULAR:
        dogru = [konu in konular for konular in gercek]
        tahmin = [konu in konular for konular in bulunan]
        if any(dogru) or any(tahmin):  # ne etikette ne tahminde geçen konunun F1'i hesaplanamaz
            konu_f1[konu] = round(float(f1_score(dogru, tahmin, zero_division=0)), 4)
    if not konu_f1:
        return None
    return {"yorum": len(tablo), "makro_f1": round(sum(konu_f1.values()) / len(konu_f1), 4), "konu_f1": konu_f1}


def olc():
    test = pd.read_csv(TEST_DOSYASI)
    test["metin"] = test["metin"].astype(str)
    demo_gercek, demo_metin = demo_etiketleri()
    yanlilik = [(duygu, f"{kelime} {cumle}") for kelime in YANLILIK_KELIMELERI for duygu, cumle in YANLILIK_CUMLELERI]

    sonuc = {"tarih": date.today().isoformat(), "test_yorumu": len(test), "demo_yorumu": len(demo_metin),
             "yanlilik_cumlesi": len(yanlilik), "modeller": []}
    sonuc["hiz"] = hiz_olc(test["metin"].head(HIZ_YORUMU).tolist())
    for ad, model in modeller():
        yanlilik_sonucu = duygu_puanla([d for d, _ in yanlilik], [c for _, c in yanlilik], model)
        sonuc["modeller"].append({
            "ad": ad,
            "test": duygu_puanla(test["etiket"].tolist(), test["metin"].tolist(), model),
            "demo": duygu_puanla(demo_gercek, demo_metin, model),
            "yanlilik": yanlilik_sonucu,
        })
        print(ad, {kume: sonuc["modeller"][-1][kume]["makro_f1"] for kume in ("test", "demo", "yanlilik")}, flush=True)
    sonuc["konu"] = konu_olc()
    SONUC_DOSYASI.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Hız:", sonuc["hiz"], "| Konu:", sonuc["konu"] or "elle etiketli küme bekleniyor")


if __name__ == "__main__":
    olc()
