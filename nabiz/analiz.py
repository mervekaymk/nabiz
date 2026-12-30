"""Her yorumun duygusunu ve konularını bulur, data/analiz.csv'ye yazar.

Duygu: yorumu okuyan bir yapay zekâ modeli (BERT) -> olumlu / olumsuz / nötr
Konu:  konu_sozlugu.json içindeki kelimeler       -> 7 konu ya da "diğer"

Karışık yorumlar: "Kumaşı güzel ama kargo geç geldi" cümlesinde yalnızca kargo olumsuzdur.
Bu yüzden yorumu parçalara böler, her konunun duygusuna kendi parçasında bakarız.
"""

import hashlib
import json
import os
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

from nabiz import veri

# transformers kütüphanesi hızlandırma için internetten hazır kod indirebiliyor;
# sahnede internet gerekmesin ve dışarıdan kod çalışmasın diye kapatıyoruz.
os.environ["USE_HUB_KERNELS"] = "NO"

ANALIZ_DOSYASI = veri.DATA / "analiz.csv"
SOZLUK_DOSYASI = Path(__file__).resolve().parent / "konu_sozlugu.json"

INCE_AYARLI_MODEL = Path(__file__).resolve().parent.parent / "models" / "berturk-nabiz"
HAZIR_MODEL = "incidelen/bert-base-multilingual-turkish-sentiment-analysis-cased"

GRUP = 32         # modele aynı anda verilen metin sayısı
EN_FAZLA_TOKEN = 128
DIGER = "diğer"
KURAL = 2  # yorumlari_coz içindeki kural değişirse bir artır


# ---------- Konu ----------

def sade(metin):
    """Küçük harfe çevirir ve Türkçe harfleri sadeleştirir: 'KALIBI' -> 'kalibi'.

    Böylece Türkçe klavye kullanmadan yazılmış yorumlar da eşleşir ("kumasi cok ince").
    Harf sayısı değişmez; eşleşen yeri asıl metinde bulabilmek için bu gereklidir.
    """
    return veri.kucuk_harf(metin).translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))


@lru_cache
def konu_desenleri():
    """Sözlüğü okur. Sonu * olan kelime ek alabilir: 'kumaş*' -> kumaşı, kumaşın..."""
    sozluk = json.loads(SOZLUK_DOSYASI.read_text(encoding="utf-8"))
    desenler = {}
    for konu, kelimeler in sozluk.items():
        parcalar = [re.escape(sade(k.rstrip("*"))) + (r"\w*" if k.endswith("*") else "") for k in kelimeler]
        desenler[konu] = re.compile(r"\b(?:" + "|".join(parcalar) + r")\b")
    return desenler


def konu_bul(metin):
    """Metindeki konuları ve eşleşen kelimeleri döndürür: {'kargo-teslimat': ['Kargo']}"""
    sade_metin = sade(metin)
    bulunan = {}
    for konu, desen in konu_desenleri().items():
        kelimeler = [metin[e.start():e.end()] for e in desen.finditer(sade_metin)]
        if kelimeler:
            bulunan[konu] = list(dict.fromkeys(kelimeler))  # sırayı bozmadan tekilleştir
    return bulunan


def parcalara_bol(metin):
    """Yorumu cümle sonlarından ve 'ama, fakat, ancak' gibi bağlaçlardan böler."""
    parcalar = re.split(r"[.!?;\n]+\s+|\s+(?=(?:ama|fakat|ancak|lakin)\s)", metin, flags=re.IGNORECASE)
    return [parca.strip() for parca in parcalar if re.search(r"\w", parca)]


# ---------- Duygu ----------

def model_adi():
    """İnce ayarlı modelimiz varsa onu, yoksa hazır modeli seçer."""
    return str(INCE_AYARLI_MODEL) if INCE_AYARLI_MODEL.exists() else HAZIR_MODEL


@lru_cache(maxsize=1)
def modeli_yukle(ad):
    """Modeli bir kez yükler. Ekran kartı (CUDA) varsa onu, yoksa işlemciyi kullanır."""
    import torch  # yavaş yüklendiği için yalnızca gerektiğinde
    from transformers import pipeline

    return pipeline("text-classification", model=ad, device=0 if torch.cuda.is_available() else -1)


# Modellerin kullandığı etiket adları -> bizim üç duygumuz
ETIKETLER = {
    "olumlu": "olumlu", "olumsuz": "olumsuz", "nötr": "nötr",
    "positive": "olumlu", "negative": "olumsuz", "neutral": "nötr",
}


def duygu_bul(metinler, ilerleme=None, ad=None):
    """Her metin için (duygu, skor) döndürür. ilerleme: 0-1 arası oran alan fonksiyon."""
    model = modeli_yukle(ad or model_adi())
    # Benzer uzunluktakiler aynı gruba düşsün diye sırala; işlem belirgin hızlanır.
    sirali = sorted(set(metinler), key=len)
    sonuclar = {}
    for bas in range(0, len(sirali), GRUP):
        grup = sirali[bas:bas + GRUP]
        for metin, sonuc in zip(grup, model(grup, batch_size=GRUP, truncation=True, max_length=EN_FAZLA_TOKEN)):
            sonuclar[metin] = (ETIKETLER[sonuc["label"].lower()], round(sonuc["score"], 3))
        if ilerleme:
            ilerleme(min(1.0, (bas + GRUP) / len(sirali)))
    return [sonuclar[metin] for metin in metinler]


# ---------- İkisini birleştirme ----------

def yorumlari_coz(metinler, ilerleme=None):
    """Yorumların duygusunu, konularını ve olumsuz konularını bulur."""
    # Modele verilecek metinler: yorumun tamamı + konu geçen parçaları
    parcalar = [[(p, konu_bul(p)) for p in parcalara_bol(metin)] for metin in metinler]
    sorulacak = list(metinler) + [p for liste in parcalar for p, konular in liste if konular]
    duygular = dict(zip(sorulacak, duygu_bul(sorulacak, ilerleme)))

    satirlar = []
    for metin, liste in zip(metinler, parcalar):
        duygu, skor = duygular[metin]
        eslesen = konu_bul(metin)
        olumsuz = {konu for p, konular in liste if konular and duygular[p][0] == "olumsuz" for konu in konular}
        # Yorumun geneli olumluysa tek bir parçaya bakıp şikâyet saymıyoruz: "Terletmiyor, bayıldım"
        # cümlesindeki "terletmiyor" gibi parçalar yanlışlıkla olumsuz görünebiliyor.
        if duygu == "olumlu":
            olumsuz = set()
        if not eslesen and duygu == "olumsuz":
            olumsuz = {DIGER}
        satirlar.append({
            "duygu": duygu,
            "duygu_skoru": skor,
            "konular": "|".join(eslesen) or DIGER,
            "olumsuz_konular": "|".join(konu for konu in [*eslesen, DIGER] if konu in olumsuz),
            "eslesen_kelimeler": json.dumps(eslesen, ensure_ascii=False),
        })
    return pd.DataFrame(satirlar)


def sozluk_surumu():
    """Kelime listesi değişince değişen kısa kod. Ölçüm sayfası sonucun hangi listeye ait olduğunu buradan anlar."""
    return hashlib.sha1(SOZLUK_DOSYASI.read_text(encoding="utf-8").encode("utf-8")).hexdigest()[:8]


def surum():
    """Model, sözlük ya da kural değişince değişen kısa kod; eski sonuçlar böylece yenilenir."""
    model = INCE_AYARLI_MODEL / "model.safetensors"
    egitim_zamani = int(model.stat().st_mtime) if model.exists() else ""
    icerik = f"{KURAL}{model_adi()}{egitim_zamani}{SOZLUK_DOSYASI.read_text(encoding='utf-8')}"
    return hashlib.sha1(icerik.encode("utf-8")).hexdigest()[:8]


def analizi_oku():
    """Kayıtlı ve güncel analiz sonuçlarını döndürür; yoksa None.

    Model ya da sözlük değiştiyse eski sonuçlar yok sayılır; yorumlar yeniden analiz edilir.
    """
    if not ANALIZ_DOSYASI.exists():
        return None
    tablo = pd.read_csv(ANALIZ_DOSYASI, keep_default_na=False, dtype={"surum": str})
    tablo = tablo[tablo["surum"] == surum()]
    return None if tablo.empty else tablo


def analiz_et(yorumlar, ilerleme=None):
    """Yeni yorumları analiz edip kaydeder. (bu yorumların sonuçları, yeni analiz edilen sayısı) döndürür.

    Eski sonuçlar dosyada kalır; örnek mağazaya geri dönünce yeniden beklemek gerekmez.
    """
    kayitli = analizi_oku()
    if kayitli is not None:
        yeni = yorumlar[~yorumlar["yorum_id"].isin(kayitli["yorum_id"])]
    else:
        yeni = yorumlar

    if len(yeni):
        sonuc = yorumlari_coz(yeni["yorum_metni"].tolist(), ilerleme)
        sonuc.insert(0, "yorum_id", yeni["yorum_id"].values)
        sonuc["surum"] = surum()
        kayitli = sonuc if kayitli is None else pd.concat([kayitli, sonuc])
        kayitli.to_csv(ANALIZ_DOSYASI, index=False, encoding="utf-8-sig")
    bu_yorumlar = kayitli[kayitli["yorum_id"].isin(yorumlar["yorum_id"])]
    return bu_yorumlar.reset_index(drop=True), len(yeni)
