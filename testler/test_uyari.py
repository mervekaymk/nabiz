"""Oran hesabı ve uyarı kuralı testi. Sayılar elle kontrol edilebilsin diye küçük tutuldu.

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m testler.test_uyari
"""

from datetime import date, timedelta

import pandas as pd

from nabiz import hesap
from nabiz.uyari import uyarilari_bul

BUGUN = date(2026, 12, 27)
KONU = "beden-kalıp"


def yorumlar(urun, gun_once, adet, olumsuz):
    """Bugünden 'gun_once' gün önce yazılmış, 'olumsuz' tanesi bedenden şikâyet eden yorumlar."""
    return [{"urun_adi": urun, "tarih": BUGUN - timedelta(days=gun_once),
             "duygu": "olumsuz" if no < olumsuz else "olumlu", "konular": [KONU],
             "olumsuz_konular": [KONU] if no < olumsuz else []} for no in range(adet)]


def uyari_urunleri(*parcalar):
    tablo = pd.DataFrame(sum(parcalar, []))
    return uyarilari_bul(tablo, BUGUN)["urun_adi"].tolist()


# 1. Olumsuz oran: 38 yorumun 11'i -> %29
tablo = pd.DataFrame(yorumlar("Elbise", 0, 38, 11))
olumsuz, gecen, toplam = hesap.konu_sayilari(tablo, KONU)
assert (olumsuz, gecen, toplam) == (11, 38, 38)
assert hesap.yuzde(hesap.oran(olumsuz, toplam)) == "%29"
assert hesap.oran(3, 0) == 0

# 2. "Son 7 gün" bugünü de sayar: 6 gün önce içeride, 7 gün önce dışarıda
sinir = pd.DataFrame(yorumlar("A", 0, 1, 0) + yorumlar("A", 6, 1, 0) + yorumlar("A", 7, 1, 0))
assert len(hesap.son_gunler(sinir, 7)) == 2

# 3. Haftalar pazartesi başlar: 27 Aralık pazar günü, 21 Aralık haftasındadır
assert hesap.haftalik_oran(tablo)["hafta"].tolist() == [date(2026, 12, 21)]

# 4. Uyarı kuralı (eski dönem 7-36 gün önce)
eski = yorumlar("A", 36, 10, 1)  # eski oran %10
assert uyari_urunleri(eski, yorumlar("A", 0, 10, 3)) == ["A"]  # %30 > 2 x %10
assert uyari_urunleri(eski, yorumlar("A", 0, 10, 2)) == []     # tam 2 kat yetmez, geçmeli
assert uyari_urunleri(eski, yorumlar("A", 0, 4, 4)) == []      # 5 yorumdan az

# 5. Yeni ürün, tüm ürünlerin ortalamasıyla karşılaştırılır (burada %10)
assert uyari_urunleri(eski, yorumlar("Yeni", 0, 5, 2)) == ["Yeni"]
assert uyari_urunleri(eski, yorumlar("Yeni", 0, 10, 2)) == []

print("Uyarı testi geçti.")
