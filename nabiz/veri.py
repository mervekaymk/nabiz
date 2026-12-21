"""Yorumları okur, kişisel veriyi temizler ve data/yorumlar.csv'ye kaydeder.

Sıra: dosya_oku -> sutunlari_tahmin_et -> yorumlari_temizle -> kaydet
Diske yalnızca temizlenmiş veri yazılır.
"""

import hashlib
import re
from datetime import datetime
from io import StringIO
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
DEMO_DOSYASI = DATA / "demo_yorumlar.csv"
YORUM_DOSYASI = DATA / "yorumlar.csv"

ZORUNLU = {"yorum_metni": "Yorum metni", "tarih": "Tarih", "puan": "Puan", "urun_adi": "Ürün adı"}
ISTEGE_BAGLI = {"pazaryeri": "Pazaryeri", "kategori": "Kategori", "urun_id": "Ürün kodu"}

# Dosyalarda sık görülen sütun adları (Türkçe harf, boşluk ve alt çizgi olmadan)
SUTUN_ADLARI = {
    "yorum_metni": ["yorummetni", "yorum", "yorumicerigi", "degerlendirme", "icerik", "review", "comment"],
    "tarih": ["tarih", "yorumtarihi", "degerlendirmetarihi", "date"],
    "puan": ["puan", "yildiz", "yildizsayisi", "rating"],
    "urun_adi": ["urunadi", "urun", "urunismi", "productname", "product"],
    "pazaryeri": ["pazaryeri", "platform", "kanal"],
    "kategori": ["kategori", "category"],
    "urun_id": ["urunid", "urunkodu", "stokkodu", "barkod"],
}

AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran",
         "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]

E_POSTA = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# İki telefon biçimi: başında 0 ya da +90 olanlar (rakamlar istediği gibi gruplanmış
# olabilir) ve başında kod olmadan 532 123 45 67 gibi yazılanlar.
TELEFON = re.compile(
    r"(?<!\d)(?:"
    r"\(?(?:\+?90|0090|0)[\s.()/-]{0,2}[2-5](?:[\s.()/-]{0,2}\d){9}"
    r"|\(?[2-5]\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}"
    r")(?!\d)"
)


def kucuk_harf(metin):
    """Türkçe kurallarla küçük harfe çevirir (İ -> i, I -> ı)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


# ---------- Dosya okuma ----------

def dosya_oku(dosya, ad):
    """CSV ya da Excel dosyasını tabloya çevirir. Bütün hücreler metin olarak okunur."""
    if ad.lower().endswith(".xlsx"):
        return pd.read_excel(dosya, dtype=str)

    icerik = dosya.read()
    try:
        metin = icerik.decode("utf-8-sig")
    except UnicodeDecodeError:
        metin = icerik.decode("cp1254")  # eski Türkçe Windows kodlaması
    # Türkçe Excel, CSV'yi noktalı virgülle ayırır; ilk satırda hangisi çoksa onu kullan.
    ilk_satir = metin.split("\n")[0]
    ayirici = max([",", ";", "\t"], key=ilk_satir.count)
    return pd.read_csv(StringIO(metin), sep=ayirici, dtype=str)


def sutunlari_tahmin_et(sutunlar):
    """Dosyadaki sütunları Nabız'ın alanlarıyla eşleştirir. Bulunamayan alan None olur."""
    def sadelestir(ad):
        ad = kucuk_harf(str(ad)).translate(str.maketrans("çğıöşü", "cgiosu"))
        return re.sub(r"[^a-z0-9]", "", ad)

    sade_adlar = {sadelestir(sutun): sutun for sutun in sutunlar}
    return {
        alan: next((sade_adlar[ad] for ad in adaylar if ad in sade_adlar), None)
        for alan, adaylar in SUTUN_ADLARI.items()
    }


# ---------- Temizleme ----------

def kisisel_veriyi_maskele(metin):
    """Telefonu [TELEFON], e-postayı [E-POSTA] yapar. (yeni metin, maskelenen sayısı) döndürür."""
    metin, e_posta_sayisi = E_POSTA.subn("[E-POSTA]", metin)
    metin, telefon_sayisi = TELEFON.subn("[TELEFON]", metin)
    return metin, e_posta_sayisi + telefon_sayisi


def tarihi_coz(metin):
    """'2026-12-24', '24.12.2026' ya da '24 Aralık 2026' -> '2026-12-24'. Okunamazsa None."""
    metin = kucuk_harf(str(metin)).strip()
    for no, ay in enumerate(AYLAR, start=1):
        metin = metin.replace(f" {ay} ", f".{no}.")
    gun_kismi = re.split(r"[ t]", metin)[0]  # varsa saati at
    for bicim in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(gun_kismi, bicim).date().isoformat()
        except ValueError:
            pass
    return None


def yorum_kimligi(satir):
    """Ürün + tarih + metinden sabit bir kimlik üretir.

    Aynı yorum her yüklemede aynı kimliği alır. Böylece tekrarlar kolayca bulunur ve
    daha önce analiz edilmiş yorum yeniden analiz edilmez.
    """
    ozet = hashlib.sha1(f"{satir.urun_adi}|{satir.tarih}|{satir.yorum_metni}".encode("utf-8"))
    return "Y" + ozet.hexdigest()[:12]


def yorumlari_temizle(ham, eslestirme):
    """Ham tabloyu temizler; (temiz tablo, rapor) döndürür.

    eslestirme: {"yorum_metni": "dosyadaki sütun adı", ...}
    """
    # Yalnızca gereken sütunları al. Kullanıcı adı ve tanımadığımız her sütun burada düşer.
    kullanilan = {alan: sutun for alan, sutun in eslestirme.items() if sutun}
    tablo = pd.DataFrame({alan: ham[sutun] for alan, sutun in kullanilan.items()})
    for alan in ISTEGE_BAGLI:
        if alan not in tablo:
            tablo[alan] = None
        tablo[alan] = tablo[alan].fillna("Belirtilmemiş")

    # Metni boş, tarihi ya da puanı okunamayan satırlar kullanılamaz; sayısı raporda görünür.
    for alan in ("yorum_metni", "urun_adi"):
        tablo[alan] = tablo[alan].fillna("").str.split().str.join(" ")
    tablo["tarih"] = tablo["tarih"].map(tarihi_coz)
    tablo["puan"] = pd.to_numeric(tablo["puan"].str.replace(",", "."), errors="coerce")
    gecerli = (
        (tablo["yorum_metni"] != "") & (tablo["urun_adi"] != "")
        & tablo["tarih"].notna() & tablo["puan"].isin([1, 2, 3, 4, 5])
    )
    tablo = tablo[gecerli].copy()
    tablo["puan"] = tablo["puan"].astype(int)

    # Önce maskele, sonra kimlik üret; böylece kimlikte telefonun izi kalmaz.
    maskeli = [kisisel_veriyi_maskele(metin) for metin in tablo["yorum_metni"]]
    tablo["yorum_metni"] = [metin for metin, _ in maskeli]
    tablo["maske_sayisi"] = [sayi for _, sayi in maskeli]

    # Tekrarları ele: aynı ürün + aynı tarih + aynı metin
    tablo["yorum_id"] = [yorum_kimligi(satir) for satir in tablo.itertuples()]
    tekrarsiz = tablo.drop_duplicates("yorum_id")

    rapor = {
        "okunan": len(ham),
        "gecersiz": int((~gecerli).sum()),
        "tekrar": len(tablo) - len(tekrarsiz),
        "maskelenen": int(tekrarsiz["maske_sayisi"].sum()),
        "kaydedilen": len(tekrarsiz),
        "silinen_sutunlar": [str(s) for s in ham.columns if s not in kullanilan.values()],
    }
    sutunlar = ["yorum_id", "pazaryeri", "urun_id", "urun_adi", "kategori", "tarih", "puan", "yorum_metni"]
    return tekrarsiz[sutunlar].sort_values("tarih").reset_index(drop=True), rapor


# ---------- Kaydetme ----------

def kaydet(tablo):
    """Temiz tabloyu data/yorumlar.csv'ye yazar; önceki verinin yerine geçer."""
    DATA.mkdir(exist_ok=True)
    tablo.to_csv(YORUM_DOSYASI, index=False, encoding="utf-8-sig")


def demo_mu(tablo):
    """Kayıtlı veri temsilî demo verisi mi? Ürün adlarına bakar."""
    demo = pd.read_csv(DEMO_DOSYASI, usecols=["urun_adi"])
    return set(tablo["urun_adi"]) <= set(demo["urun_adi"])


def yorumlari_yukle():
    """Kayıtlı temiz yorumları döndürür; henüz veri yoksa None."""
    if not YORUM_DOSYASI.exists():
        return None
    return pd.read_csv(YORUM_DOSYASI)
