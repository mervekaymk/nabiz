"""Satıcının "Sınıflandırma yanlış" düzeltmelerini saklar ve uygular.

Düzeltme varsa her ekranda ve her hesapta modelin sonucunun yerine geçer.
Kayıtlar ileride modelin yeniden eğitiminde etiket olarak kullanılabilir.
"""

import pandas as pd

from nabiz import veri

DOSYA = veri.DATA / "geri_bildirim.csv"
SUTUNLAR = ["yorum_id", "yorum_metni", "dogru_duygu", "dogru_konular", "dogru_olumsuz_konular"]
DIGER = "diğer"


def oku():
    """Kayıtlı düzeltmeler; hiç yoksa boş tablo."""
    if not DOSYA.exists():
        return pd.DataFrame(columns=SUTUNLAR)
    return pd.read_csv(DOSYA, keep_default_na=False)


def kaydet(yorum_id, yorum_metni, duygu, konular, olumsuz_konular):
    """Bir yorumun doğru sonucunu yazar. Aynı yorum yeniden düzeltilirse son kayıt geçerlidir."""
    if duygu == "olumsuz" and not olumsuz_konular:
        olumsuz_konular = [DIGER]
    # Şikâyet edilen konu, sözü geçen konular listesinde de bulunmalı
    konular = list(dict.fromkeys([*konular, *olumsuz_konular])) or [DIGER]
    if len(konular) > 1 and DIGER in konular:
        konular.remove(DIGER)
        olumsuz_konular = [konu for konu in olumsuz_konular if konu != DIGER]

    satir = pd.DataFrame([[yorum_id, yorum_metni, duygu, "|".join(konular), "|".join(olumsuz_konular)]],
                         columns=SUTUNLAR)
    tablo = pd.concat([geri_al(yorum_id, yaz=False), satir])
    tablo.to_csv(DOSYA, index=False, encoding="utf-8-sig")


def geri_al(yorum_id, yaz=True):
    """Bir yorumun düzeltmesini siler; ekranda yeniden modelin sonucu görünür."""
    tablo = oku()
    tablo = tablo[tablo["yorum_id"] != yorum_id]
    if yaz:
        tablo.to_csv(DOSYA, index=False, encoding="utf-8-sig")
    return tablo


def uygula(tablo):
    """Düzeltilmiş yorumlarda modelin sonucunu satıcının düzeltmesiyle değiştirir."""
    duzeltmeler = oku().set_index("yorum_id")
    tablo = tablo.assign(duzeltildi=tablo["yorum_id"].isin(duzeltmeler.index))
    for sutun, dogru in [("duygu", "dogru_duygu"), ("konular", "dogru_konular"),
                         ("olumsuz_konular", "dogru_olumsuz_konular")]:
        tablo[sutun] = tablo["yorum_id"].map(duzeltmeler[dogru]).fillna(tablo[sutun])
    return tablo
