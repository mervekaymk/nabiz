"""Satıcının "Yapıldı" işaretlerini saklar ve aksiyonun etkisini hesaplar."""

import json
from datetime import date, timedelta

from nabiz import hesap, veri

DOSYA = veri.DATA / "aksiyon_gecmisi.json"

# Demo hikâyesi: taytın beden tablosu 1 Aralık'ta güncellendi, şikâyetler azaldı.
DEMO_KAYDI = {"urun_adi": "Yüksek Bel Spor Tayt", "konu": "beden-kalıp", "tarih": "2026-12-01",
              "aksiyon": "Beden tablosu güncellendi."}


def oku():
    """Kayıtlı aksiyonlar, en yenisi başta."""
    if not DOSYA.exists():
        return []
    return sorted(json.loads(DOSYA.read_text(encoding="utf-8")), key=lambda kayit: kayit["tarih"], reverse=True)


def yaz(kayitlar):
    DOSYA.write_text(json.dumps(kayitlar, ensure_ascii=False, indent=2), encoding="utf-8")


def demo_kaydini_yukle():
    """Aksiyon geçmişini demo verisinin başlangıç hâline getirir."""
    yaz([DEMO_KAYDI])


def yapildi_mi(urun, konu, ilk_gun):
    """Bu ürün ve konu için ilk_gun'den sonra bir aksiyon işaretlenmiş mi?"""
    return any(k["urun_adi"] == urun and k["konu"] == konu and k["tarih"] >= ilk_gun.isoformat() for k in oku())


def isaretle(urun, konu, aksiyon, tarih):
    """'Yapıldı' kaydı ekler."""
    yaz([*oku(), {"urun_adi": urun, "konu": konu, "tarih": tarih.isoformat(), "aksiyon": aksiyon}])


def isareti_kaldir(urun, konu, ilk_gun):
    """Bu dönemde konan 'Yapıldı' işaretini siler; eski kayıtlara dokunmaz."""
    yaz([k for k in oku() if not (k["urun_adi"] == urun and k["konu"] == konu
                                  and k["tarih"] >= ilk_gun.isoformat())])


def etki(tablo, kayit):
    """Aksiyondan önceki ve sonraki olumsuz oranlar ile haftalık seri."""
    urun = tablo[tablo["urun_adi"] == kayit["urun_adi"]]
    gun = date.fromisoformat(kayit["tarih"])
    once = hesap.konu_sayilari(urun[urun["tarih"] < gun], kayit["konu"])
    # Aksiyon günü gelen yorumlar henüz değişikliği görmemiştir; "sonra" ertesi gün başlar.
    sonra = hesap.konu_sayilari(urun[urun["tarih"] >= gun + timedelta(days=1)], kayit["konu"])
    return {"once": once, "sonra": sonra, "haftalik": hesap.haftalik_oran(urun, kayit["konu"])}
