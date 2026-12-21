"""Olumsuz yorumlardaki ani artışı bulur.

Kural: Bir ürünün bir konudaki olumsuz oranı son 7 günde, önceki 30 günün oranının
2 katını geçerse ve son 7 günde o konuda en az 5 yorum varsa uyarı verilir.
"""

from nabiz import hesap

YENI_GUN, ESKI_GUN = 7, 30
KAT = 2
EN_AZ_YORUM = 5


def uyarilari_bul(tablo, bugun):
    """Kurala uyan ürün-konu ikililerini, oranı en yüksek olan başta olacak şekilde döndürür."""
    sayilar = hesap.karsilastir(tablo, bugun, YENI_GUN, ESKI_GUN)
    artan = sayilar["yeni_oran"] > KAT * sayilar["eski_oran"]
    yeterli = sayilar["gecen"] >= EN_AZ_YORUM
    return sayilar[artan & yeterli].sort_values("yeni_oran", ascending=False, ignore_index=True)
