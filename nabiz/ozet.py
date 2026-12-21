"""Haftanın en önemli bulgularını seçer ve cümleye döker.

Sayılar hesap.py'den gelir; şablon yalnızca yerlerine koyar, kendisi sayı üretmez.
"""

import html
import json
from collections import Counter
from datetime import timedelta
from pathlib import Path

from nabiz import hesap
from nabiz.veri import kucuk_harf

YENI_GUN, ESKI_GUN = 14, 30  # "son 14 gün" ile ondan önceki ay karşılaştırılır
BULGU_SAYISI = 5
EN_AZ_SIKAYET = 3
KAYNAK_YORUM = 3
EN_FAZLA_KAT = 3

KONU_BILGISI = json.loads((Path(__file__).resolve().parent / "aksiyonlar.json").read_text(encoding="utf-8"))


def haftalar(tablo):
    """Seçilebilecek haftaların son günleri (pazar), en yenisi başta."""
    bugun = hesap.bugun(tablo)
    pazarlar = {gun + timedelta(days=6 - gun.weekday()) for gun in tablo["tarih"]}
    return sorted({min(pazar, bugun) for pazar in pazarlar}, reverse=True)


def puan(satir):
    """Önem puanı: olumsuz yorum sayısı x oranın kaç katına çıktığı.

    Önceki dönemde hiç şikâyet yoksa sıfıra bölmemek için 1 şikâyet varmış gibi hesaplanır.
    Önceki oran çok küçükse kat aşırı büyür (%1 -> %30 = 30 kat); az şikâyetli bir konu çok
    şikâyetli olanın önüne geçmesin diye kat en fazla 3 sayılır.
    """
    eski_oran = satir["eski_oran"] or hesap.oran(1, satir["eski_toplam"])
    kat = satir["yeni_oran"] / eski_oran if eski_oran else 1
    return satir["olumsuz"] * min(kat, EN_FAZLA_KAT)


def bulgulari_hesapla(tablo, son_gun):
    """Seçilen haftanın en önemli bulgularını sayıları ve kaynak yorumlarıyla döndürür."""
    sayilar = hesap.karsilastir(tablo, son_gun, YENI_GUN, ESKI_GUN)
    sayilar = sayilar[sayilar["olumsuz"] >= EN_AZ_SIKAYET]
    bulgular = sorted(sayilar.to_dict("records"), key=puan, reverse=True)[:BULGU_SAYISI]

    donem = hesap.donem(tablo, son_gun - timedelta(days=YENI_GUN - 1), son_gun)
    for bulgu in bulgular:
        konu = bulgu["konu"]
        sikayetler = donem[(donem["urun_adi"] == bulgu["urun_adi"])
                           & donem["olumsuz_konular"].map(lambda konular: konu in konular)]
        sikayetler = sikayetler.sort_values("tarih", ascending=False)
        bulgu["yorumlar"] = sikayetler.head(KAYNAK_YORUM).to_dict("records")
        bulgu["kelimeler"] = sik_gecen_kelimeler(sikayetler, konu)
        bulgu["aksiyon"] = KONU_BILGISI[konu]["aksiyon"]
        bulgu["cumle"] = cumle_yaz(bulgu)
    return bulgular


def sik_gecen_kelimeler(sikayetler, konu, adet=3):
    """Şikâyetlerde bu konuyla eşleşen kelimelerden en sık geçenler."""
    sayac = Counter()
    for eslesen in sikayetler["eslesen_kelimeler"]:
        sayac.update({kucuk_harf(kelime) for kelime in json.loads(eslesen).get(konu, [])})
    return [kelime for kelime, _ in sayac.most_common(adet)]


def iyelik_eki(sayi):
    """Sayının okunuşuna uyan ek: 11 -> 'i (on biri), 6 -> 'sı (altısı), 30 -> 'u (otuzu)."""
    birler = {1: "i", 2: "si", 3: "ü", 4: "ü", 5: "i", 6: "sı", 7: "si", 8: "i", 9: "u"}
    onlar = {1: "u", 2: "si", 3: "u", 4: "ı", 5: "si", 6: "ı", 7: "i", 8: "i", 9: "ı"}
    if sayi % 10:
        return "'" + birler[sayi % 10]
    if sayi % 100:
        return "'" + onlar[sayi // 10 % 10]
    return "'ü" if sayi % 1000 else "'i"  # yüzü, bini


def cumle_yaz(bulgu):
    """Hesaplanmış sayıları şablon cümleye yerleştirir."""
    onceki = "yeni ürün, mağaza ortalaması" if bulgu["yeni_urun"] else "önceki ay"
    return (f"{bulgu['urun_adi']}: son {YENI_GUN} gündeki {bulgu['toplam']} yorumun "
            f"{bulgu['olumsuz']}{iyelik_eki(bulgu['olumsuz'])} {KONU_BILGISI[bulgu['konu']]['sikayet']} "
            f"({hesap.yuzde(bulgu['yeni_oran'])}; {onceki} {hesap.yuzde(bulgu['eski_oran'])}).")


def baslik_yaz(bulgular):
    """E-postanın konu satırı."""
    if not bulgular:
        return "Bu hafta öne çıkan bir sorun yok"
    return f"Bu hafta {len({bulgu['urun_adi'] for bulgu in bulgular})} ürün dikkat istiyor"


def eposta_html(bulgular, son_gun, temsili=False):
    """Özeti telefon genişliğinde bir e-posta kartı olarak HTML'e çevirir."""
    alt_not = '<div style="padding:10px 0;color:#666;font-size:12px">Veriler temsilîdir.</div>' if temsili else ""
    kartlar = ""
    for no, bulgu in enumerate(bulgular, start=1):
        yorumlar = "".join(
            f'<div style="margin:6px 0;padding:6px 10px;border-left:3px solid #c9d3e6;color:#444;font-size:14px">'
            f'{html.escape(yorum["yorum_metni"])}</div>' for yorum in bulgu["yorumlar"]
        )
        kartlar += (
            f'<div style="padding:16px 0;border-top:1px solid #e6e9ef">'
            f'<div style="font-weight:600;line-height:1.4">{no}. {html.escape(bulgu["cumle"])}</div>{yorumlar}'
            f'<div style="margin-top:10px;padding:10px;background:#eef3fb;border-radius:8px;font-size:14px">'
            f'<b>Öneri:</b> {html.escape(bulgu["aksiyon"])}</div></div>'
        )
    return (
        '<div style="max-width:375px;margin:0 auto;border:1px solid #d5dbe6;border-radius:16px;overflow:hidden;'
        'background:#fff;color:#191919;font-family:Segoe UI,Arial,sans-serif;font-size:15px">'
        '<div style="background:#1f3a6e;color:#fff;padding:16px">'
        f'<div style="font-size:13px">Nabız · Haftalık özet · {hesap.tarih_yaz(son_gun)}</div>'
        f'<div style="font-size:20px;font-weight:700;margin-top:4px">{baslik_yaz(bulgular)}</div></div>'
        f'<div style="padding:0 16px 8px">{kartlar}{alt_not}</div></div>'
    )


def eposta_dosyasi(bulgular, son_gun, temsili=False):
    """İndirilecek, tek başına açılabilen HTML dosyası."""
    return ('<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{baslik_yaz(bulgular)}</title></head><body style="margin:16px;background:#f3f6fb">'
            f'{eposta_html(bulgular, son_gun, temsili)}</body></html>')
