"""Haftalık özet testi: bulgu seçimi, cümledeki sayılar, ekler, aksiyon ve dil modeli güvencesi.

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m testler.test_ozet
"""

import tempfile
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from nabiz import aksiyon, ozet
from nabiz.dil_modeli import guvenli_sec

BUGUN = date(2026, 12, 27)


def yorumlar(urun, gun_once, adet, olumsuz, konu="beden-kalıp"):
    return [{"urun_adi": urun, "tarih": BUGUN - timedelta(days=gun_once), "puan": 1, "konular": [konu],
             "yorum_metni": "Kalıbı <b>dar</b>", "duygu": "olumsuz" if no < olumsuz else "olumlu",
             "olumsuz_konular": [konu] if no < olumsuz else [],
             "eslesen_kelimeler": '{"beden-kalıp": ["Kalıbı", "dar"]}'} for no in range(adet)]


# 1. Planın örneği: 38 yorumun 11'i (%29), önceki ay 50 yorumun 3'ü (%6)
tablo = pd.DataFrame(
    yorumlar("Elbise", 50, 1, 0) + yorumlar("Elbise", 20, 50, 3) + yorumlar("Elbise", 0, 38, 11)
    + yorumlar("Etek", 50, 1, 0) + yorumlar("Etek", 20, 50, 0) + yorumlar("Etek", 3, 40, 3)   # önceki oran 0
    + yorumlar("Bluz", 50, 1, 0) + yorumlar("Bluz", 3, 10, 2)                                  # 3 şikâyetten az
)
bulgular = ozet.bulgulari_hesapla(tablo, BUGUN)
assert [bulgu["urun_adi"] for bulgu in bulgular] == ["Elbise", "Etek"]
assert bulgular[0]["cumle"] == ("Elbise: son 14 gündeki 38 yorumun 11'i beden ya da kalıptan şikâyet ediyor "
                                "(%29; önceki ay %6).")
assert len(bulgular[0]["yorumlar"]) == 3
assert ozet.baslik_yaz(bulgular) == "Bu hafta 2 ürün dikkat istiyor"
assert ozet.haftalar(tablo)[0] == BUGUN

# 2. Sayı ekleri
assert [ozet.iyelik_eki(n) for n in (2, 3, 6, 9, 10, 11, 20, 30, 40, 100)] == [
    "'si", "'ü", "'sı", "'u", "'u", "'i", "'si", "'u", "'ı", "'ü"]

# 3. E-postada yorum metni zararsız hâle getirilir
assert "<b>dar</b>" not in ozet.eposta_html(bulgular, BUGUN)

# 4. Dil modeli sayıyı ya da ürün adını değiştirirse şablon kalır
sablon = bulgular[0]["cumle"]
iyi = "Elbise için son 14 günde gelen 38 yorumun 11'i kalıptan yakınıyor (%29; önceki ay %6)."
assert guvenli_sec(sablon, iyi, "Elbise") == iyi
assert guvenli_sec(sablon, iyi.replace("%29", "%30"), "Elbise") == sablon
assert guvenli_sec(sablon, iyi.replace("Elbise", "Ürün"), "Elbise") == sablon

# 5. "Yapıldı" kaydı ve etki
with tempfile.TemporaryDirectory() as klasor:
    aksiyon.DOSYA = Path(klasor) / "aksiyon.json"  # gerçek kayda dokunma
    aksiyon.demo_kaydini_yukle()
    ilk_gun = BUGUN - timedelta(days=13)
    aksiyon.isaretle("Elbise", "beden-kalıp", "Not eklendi", BUGUN)
    assert aksiyon.yapildi_mi("Elbise", "beden-kalıp", ilk_gun)
    aksiyon.isareti_kaldir("Elbise", "beden-kalıp", ilk_gun)
    assert not aksiyon.yapildi_mi("Elbise", "beden-kalıp", ilk_gun)
    assert aksiyon.oku() == [aksiyon.DEMO_KAYDI]  # başka kayıt silinmedi
kayit = {"urun_adi": "Elbise", "konu": "beden-kalıp", "tarih": "2026-12-15"}
etki = aksiyon.etki(tablo, kayit)
assert etki["once"] == (3, 51, 51) and etki["sonra"] == (11, 38, 38)

print("Özet testi geçti.")
