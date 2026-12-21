"""Trendyol ürün linkinden herkese açık yorumları toplar.

Nasıl çalışır?
  Trendyol'un "/yorumlar" sayfası, fotoğraflı yorumların ilk 30'unu sayfanın içinde
  hazır (JSON olarak) gönderir. Biz yalnızca bu sayfayı açıp o kısmı okuruz.

Sınırlarımız:
  - Sitenin robots.txt dosyasına uyarız. Kalan yorumları veren servis
    (apigw.trendyol.com) ve mağaza ürün listesi otomatik erişime kapalı olduğu için
    kullanılmaz. Bu yüzden ürün başına en fazla 30 yorum gelir.
  - İki istek arasında en az 2 saniye beklenir.
  - Kullanıcı adı ve profil bilgisi hiç okunmaz.
  - Site engellerse engeli aşmaya çalışmayız; önceden toplanan veri kullanılır.
"""

import json
import re
import time
from datetime import date, datetime
from urllib.parse import parse_qs, urlparse

import pandas as pd
import requests

from nabiz import veri

ONBELLEK = veri.DATA / "toplanan"
SON_TOPLAMA = ONBELLEK / "son_toplama.json"

BEKLEME = 2  # iki istek arasındaki en kısa süre (saniye)
EN_FAZLA_URUN = 20
VERI_BASI = 'window["__review-detail__PROPS"]='  # sayfada yorum verisinin başladığı yer

son_istek_ani = 0.0


class ToplamaHatasi(Exception):
    """Kullanıcıya gösterilecek Türkçe hata mesajını taşır."""


class SiteEngeli(ToplamaHatasi):
    """Site erişimi reddetti; kalan ürünler denenmez."""


# ---------- Link okuma ----------

def linkleri_coz(metin):
    """Her satırdaki ürün linkini çözer. (ürünler, hata mesajları) döndürür."""
    urunler, hatalar = {}, []
    for satir in metin.split():
        adres = urlparse(satir if "://" in satir else "https://" + satir)
        # Yalnızca gerçek Trendyol adresleri kabul edilir.
        if adres.hostname not in ("www.trendyol.com", "trendyol.com", "m.trendyol.com"):
            hatalar.append(f"Trendyol linki değil: {satir[:80]}")
            continue
        eslesme = re.match(r"^/[\w%.-]+/[\w%.-]+-p-(\d+)", adres.path)
        if not eslesme:
            if "/magaza/" in adres.path:
                hatalar.append("Mağaza sayfaları otomatik taramaya kapalı. Ürün linklerini tek tek yapıştırın.")
            else:
                hatalar.append(f"Ürün linki değil: {satir[:80]}")
            continue

        satici_id = parse_qs(adres.query).get("merchantId", [""])[0]
        satici_id = satici_id if satici_id.isdigit() else ""
        # Reklam ve takip eklerini at, yalnızca ürün ve satıcı bilgisi kalsın.
        yorum_adresi = f"https://www.trendyol.com{eslesme[0]}/yorumlar"
        if satici_id:
            yorum_adresi += f"?merchantId={satici_id}"
        urunler[eslesme[1], satici_id] = {
            "urun_id": eslesme[1], "satici_id": satici_id, "adres": yorum_adresi,
        }
    if len(urunler) > EN_FAZLA_URUN:
        hatalar.append(f"Bir seferde en fazla {EN_FAZLA_URUN} ürün toplanır; kalan linkler atlandı.")
    return list(urunler.values())[:EN_FAZLA_URUN], hatalar


# ---------- Sayfayı açma ve okuma ----------

def sayfa_getir(adres):
    """Sayfayı açar. Gerekirse önceki istekten bu yana 2 saniye geçmesini bekler."""
    global son_istek_ani
    time.sleep(max(0, BEKLEME - (time.monotonic() - son_istek_ani)))
    try:
        yanit = requests.get(adres, timeout=20)
    except requests.Timeout:
        raise ToplamaHatasi("Trendyol zamanında yanıt vermedi.")
    except requests.RequestException:
        raise ToplamaHatasi("Trendyol'a bağlanılamadı. İnternet bağlantınızı kontrol edin.")
    finally:
        son_istek_ani = time.monotonic()

    if yanit.status_code in (401, 403, 429):
        raise SiteEngeli("Trendyol şu an otomatik erişime izin vermiyor.")
    if yanit.status_code == 404:
        raise ToplamaHatasi("Ürün sayfası bulunamadı.")
    if yanit.status_code != 200:
        raise ToplamaHatasi(f"Trendyol beklenmeyen bir yanıt verdi (kod {yanit.status_code}).")
    yanit.encoding = "utf-8"
    return yanit.text


def yorumlari_ayikla(html, yalniz_bu_satici=True):
    """Sayfanın içindeki JSON'dan yorumları çıkarır. (tablo, ürün bilgisi) döndürür."""
    try:
        baslangic = html.index(VERI_BASI) + len(VERI_BASI)
        sayfa, _ = json.JSONDecoder().raw_decode(html, baslangic)
        urun = sayfa["product"]
        satici = urun["merchantListing"]["merchant"]["name"]
        bilgi = {"urun_adi": f"{urun['brand']['name']} {urun['name']}", "kaynak": f"satıcı: {satici}" if yalniz_bu_satici else "bütün satıcılar"}
        hepsi = (sayfa.get("reviewImages") or {}).get("content") or []

        satirlar = {}
        for yorum in hepsi:
            # Aynı ürün sayfasını birden fazla satıcı paylaşabilir; diğerlerini ayıkla.
            if yalniz_bu_satici and yorum["sellerName"] != satici:
                continue
            # Birden çok fotoğraflı yorum listede tekrar eder; numarası aynıysa tek say.
            satirlar[yorum["reviewId"]] = {
                "pazaryeri": "Trendyol",
                "urun_id": str(urun["id"]),
                "urun_adi": bilgi["urun_adi"],
                "kategori": urun["category"]["name"],
                "tarih": datetime.fromtimestamp(yorum["lastModifiedDate"] / 1000).date().isoformat(),
                "puan": str(yorum["rate"]),
                "yorum_metni": yorum["comment"],
            }
    except (ValueError, KeyError, TypeError):
        raise ToplamaHatasi("Trendyol'un sayfa yapısı değişmiş; yorumlar okunamadı.")
    return pd.DataFrame(satirlar.values()), bilgi


# ---------- Önbellek ----------

def onbellegi_oku(anahtar="*"):
    """Daha önce toplanan yorumları döndürür; yoksa None."""
    dosyalar = sorted(ONBELLEK.glob(f"{anahtar}_*.csv"))
    if not dosyalar:
        return None
    tablolar = [pd.read_csv(dosya, dtype={"urun_id": str}) for dosya in dosyalar]
    return pd.concat(tablolar).drop_duplicates("yorum_id").sort_values("tarih").reset_index(drop=True)


def yenileri_kaydet(anahtar, tablo):
    """Yalnızca önbellekte olmayan yorumları bugünün dosyasına ekler; sayısını döndürür."""
    eski = onbellegi_oku(anahtar)
    yeni = tablo if eski is None else tablo[~tablo["yorum_id"].isin(eski["yorum_id"])]
    if len(yeni):
        ONBELLEK.mkdir(parents=True, exist_ok=True)
        dosya = ONBELLEK / f"{anahtar}_{date.today().isoformat()}.csv"
        if dosya.exists():
            yeni_dosya = pd.concat([pd.read_csv(dosya, dtype={"urun_id": str}), yeni])
        else:
            yeni_dosya = yeni
        yeni_dosya.to_csv(dosya, index=False, encoding="utf-8-sig")
    return len(yeni)


def son_toplama_zamani():
    """Son başarılı toplamanın zamanı ('21.12.2026 15:30'); hiç yapılmadıysa None."""
    if not SON_TOPLAMA.exists():
        return None
    return json.loads(SON_TOPLAMA.read_text(encoding="utf-8"))["zaman"]


# ---------- Hepsini birleştiren fonksiyon ----------

def urunu_topla(urun, yalniz_bu_satici=True):
    """Tek ürünün yorumlarını toplar, temizler ve önbelleğe ekler."""
    ham, bilgi = yorumlari_ayikla(sayfa_getir(urun["adres"]), yalniz_bu_satici)
    if ham.empty:
        raise ToplamaHatasi("Sayfada bu seçime uyan fotoğraflı yorum yok.")

    # Dosya yüklemeyle aynı temizlikten geçer: maskeleme ve tekrar eleme
    temiz, _ = veri.yorumlari_temizle(ham, {sutun: sutun for sutun in ham.columns})
    kapsam = urun["satici_id"] or "satici" if yalniz_bu_satici else "tum"
    yeni = yenileri_kaydet(f"{urun['urun_id']}-{kapsam}", temiz)

    ONBELLEK.mkdir(parents=True, exist_ok=True)
    zaman = datetime.now().strftime("%d.%m.%Y %H:%M")
    SON_TOPLAMA.write_text(json.dumps({"zaman": zaman}), encoding="utf-8")
    return {**bilgi, "toplanan": len(temiz), "yeni": yeni, "yorumlar": temiz}
