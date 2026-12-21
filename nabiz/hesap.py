"""Ekranlarda görünen bütün sayılar burada hesaplanır.

Pano, uyarılar ve haftalık özet aynı fonksiyonları kullanır; bu yüzden aynı sayıyı gösterir.

Olumsuz oran tanımı (her yerde aynı):
  ürünün o dönemde o konuda olumsuz olan yorum sayısı / ürünün o dönemdeki tüm yorum sayısı
"""

from datetime import timedelta

import pandas as pd

from nabiz import analiz, geri_bildirim, veri

KONULAR = list(analiz.konu_desenleri())  # 7 konu, sözlükteki sırayla
AYLAR = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def verileri_birlestir():
    """Yorumları analiz sonuçları ve satıcı düzeltmeleriyle birleştirir. Analiz yoksa None."""
    yorumlar, sonuclar = veri.yorumlari_yukle(), analiz.analizi_oku()
    if yorumlar is None or sonuclar is None:
        return None
    tablo = yorumlar.merge(sonuclar, on="yorum_id")
    if tablo.empty:
        return None
    tablo = geri_bildirim.uygula(tablo)
    tablo["tarih"] = pd.to_datetime(tablo["tarih"]).dt.date
    # "a|b" metnini listeye çevir; böylece konu aramak kolaylaşır
    for sutun in ("konular", "olumsuz_konular"):
        tablo[sutun] = tablo[sutun].map(lambda metin: metin.split("|") if metin else [])
    return tablo


def bugun(tablo):
    """Verideki son yorum tarihi. Bilgisayarın tarihi değil; sonuç her gün aynı kalsın diye."""
    return tablo["tarih"].max()


def donem(tablo, ilk, son):
    """İki tarih arasındaki (ikisi de dahil) yorumlar."""
    return tablo[(tablo["tarih"] >= ilk) & (tablo["tarih"] <= son)]


def son_gunler(tablo, gun):
    """Son 'gun' günün yorumları."""
    return donem(tablo, bugun(tablo) - timedelta(days=gun - 1), bugun(tablo))


def konu_sayilari(tablo, konu):
    """(o konuda olumsuz yorum, o konudan söz eden yorum, tüm yorum) sayıları."""
    olumsuz = sum(konu in konular for konular in tablo["olumsuz_konular"])
    gecen = sum(konu in konular for konular in tablo["konular"])
    return olumsuz, gecen, len(tablo)


def oran(pay, payda):
    """Bölme işlemi; payda 0 ise 0 döndürür."""
    return pay / payda if payda else 0.0


def yuzde(deger):
    """0.29 -> '%29'"""
    return f"%{100 * deger:.0f}"


def tarih_yaz(tarih):
    """2026-12-27 -> '27 Ara'"""
    return f"{tarih.day} {AYLAR[tarih.month - 1]}"


def karsilastir(tablo, son_gun, yeni_gun, eski_gun):
    """Her ürün-konu için son 'yeni_gun' günü, ondan önceki 'eski_gun' günle karşılaştırır.

    Uyarılar (7 / 30 gün) ve haftalık özet (14 / 30 gün) bu fonksiyonu kullanır.
    """
    yeni_ilk = son_gun - timedelta(days=yeni_gun - 1)
    eski_ilk = yeni_ilk - timedelta(days=eski_gun)
    yeni = donem(tablo, yeni_ilk, son_gun)
    eski = donem(tablo, eski_ilk, yeni_ilk - timedelta(days=1))

    satirlar = []
    for urun, yorumlar in yeni.groupby("urun_adi"):
        # Yeni üründe kendi geçmişi yetmez; tüm ürünlerin ortalamasıyla karşılaştır.
        yeni_urun = bool(tablo.loc[tablo["urun_adi"] == urun, "tarih"].min() > eski_ilk)
        gecmis = eski if yeni_urun else eski[eski["urun_adi"] == urun]
        for konu in KONULAR:
            olumsuz, gecen, toplam = konu_sayilari(yorumlar, konu)
            eski_olumsuz, _, eski_toplam = konu_sayilari(gecmis, konu)
            satirlar.append({
                "urun_adi": urun, "konu": konu, "yeni_urun": yeni_urun,
                "olumsuz": olumsuz, "gecen": gecen, "toplam": toplam, "yeni_oran": oran(olumsuz, toplam),
                "eski_toplam": eski_toplam, "eski_oran": oran(eski_olumsuz, eski_toplam),
            })
    return pd.DataFrame(satirlar)


def urun_konu_tablosu(tablo):
    """Isı haritası için her ürün-konu ikilisinin sayıları."""
    satirlar = []
    for urun, yorumlar in tablo.groupby("urun_adi"):
        for konu in KONULAR:
            olumsuz, gecen, toplam = konu_sayilari(yorumlar, konu)
            satirlar.append({"urun_adi": urun, "konu": konu, "olumsuz": olumsuz, "gecen": gecen,
                             "toplam": toplam, "oran": oran(olumsuz, toplam)})
    return pd.DataFrame(satirlar)


def ortak_konu_puanlari(turlar):
    """Konu ölçümlerini adil karşılaştırır: hepsinde ölçülebilen konuların sayısı ve her turun ortalaması.

    Bir turda hiç geçmeyen konu o turun ortalamasına girmez; bu yüzden genel puanlar birebir kıyaslanamaz.
    """
    ortak = [konu for konu in KONULAR if all(konu in tur["konu_f1"] for tur in turlar)]
    return len(ortak), [sum(tur["konu_f1"][konu] for konu in ortak) / len(ortak) for tur in turlar]


def haftalik_oran(tablo, konu=None):
    """Hafta hafta (pazartesi başlar) olumsuz oran. konu verilirse yalnızca o konudaki."""
    haftalar = tablo["tarih"].map(lambda gun: gun - timedelta(days=gun.weekday()))
    satirlar = []
    for hafta, yorumlar in tablo.groupby(haftalar):
        if konu:
            olumsuz = konu_sayilari(yorumlar, konu)[0]
        else:
            olumsuz = int((yorumlar["duygu"] == "olumsuz").sum())
        satirlar.append({"hafta": hafta, "olumsuz": olumsuz, "toplam": len(yorumlar),
                         "oran": oran(olumsuz, len(yorumlar))})
    return pd.DataFrame(satirlar)
