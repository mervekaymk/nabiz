"""Olumsuz yorumlardaki ani artışı bulur.

Kural: Bir ürünün bir konudaki olumsuz oranı son 7 günde, önceki 30 günün oranının
2 katını geçerse ve son 7 günde o konuda en az 5 yorum varsa uyarı verilir.
"""

from datetime import timedelta

import pandas as pd

from nabiz import hesap

YENI_GUN, ESKI_GUN = 7, 30
KAT = 2
EN_AZ_YORUM = 5


def uyarilari_bul(tablo, bugun):
    """Kurala uyan ürün-konu ikililerini, oranı en yüksek olan başta olacak şekilde döndürür."""
    yeni_ilk = bugun - timedelta(days=YENI_GUN - 1)
    eski_ilk = yeni_ilk - timedelta(days=ESKI_GUN)
    yeni = hesap.donem(tablo, yeni_ilk, bugun)
    eski = hesap.donem(tablo, eski_ilk, yeni_ilk - timedelta(days=1))

    uyarilar = []
    for urun, yorumlar in yeni.groupby("urun_adi"):
        # Yeni üründe kendi geçmişi yetmez; tüm ürünlerin ortalamasıyla karşılaştır.
        yeni_urun = tablo.loc[tablo["urun_adi"] == urun, "tarih"].min() > eski_ilk
        gecmis = eski if yeni_urun else eski[eski["urun_adi"] == urun]

        for konu in hesap.KONULAR:
            olumsuz, gecen, toplam = hesap.konu_sayilari(yorumlar, konu)
            eski_olumsuz, _, eski_toplam = hesap.konu_sayilari(gecmis, konu)
            yeni_oran = hesap.oran(olumsuz, toplam)
            eski_oran = hesap.oran(eski_olumsuz, eski_toplam)
            if gecen >= EN_AZ_YORUM and yeni_oran > KAT * eski_oran:
                uyarilar.append({"urun_adi": urun, "konu": konu, "eski_oran": eski_oran, "yeni_oran": yeni_oran,
                                 "olumsuz": olumsuz, "toplam": toplam, "yeni_urun": bool(yeni_urun)})
    sutunlar = ["urun_adi", "konu", "eski_oran", "yeni_oran", "olumsuz", "toplam", "yeni_urun"]
    return pd.DataFrame(uyarilar, columns=sutunlar).sort_values("yeni_oran", ascending=False, ignore_index=True)
