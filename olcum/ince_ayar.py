"""BERTurk modelini Türkçe ürün yorumlarıyla ince ayarlar (olumlu / olumsuz / nötr).

Çalıştırma (proje klasöründe):
  .venv\\Scripts\\python -m olcum.ince_ayar            asıl eğitim (yaklaşık 25 dakika)
  .venv\\Scripts\\python -m olcum.ince_ayar --deneme   kısa deneme, model kaydedilmez

Veri: TRSAv1, 150 bin etiketli Türkçe e-ticaret yorumu (Hugging Face).

Neden "giydirme" yapıyoruz?
  TRSAv1 ağırlıkla kozmetik yorumudur; içinde giyim kelimesi geçen yorumların neredeyse
  tamamı olumsuzdur. Model böyle eğitilirse "kumaş" görünce cümleye bakmadan olumsuz der.
  Bunu önlemek için iki şey yapıyoruz:
  1. Kozmetik yorumlarının bir kısmını giyim yorumuna çeviriyoruz; etiket aynı kalır.
     "Kokusu çok güzel" -> "Kumaşı çok güzel",  "Çok beğendim" -> "Elbise çok beğendim"
  2. Olumsuz giyim yorumlarının yalnızca bir kısmını eğitimde bırakıyoruz.
  Demo yorumları eğitimde hiç kullanılmaz.
"""

import os

os.environ["USE_HUB_KERNELS"] = "NO"  # internetten hazır kod indirmesin

import random
import re
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import torch
from datasets import load_dataset
from sklearn.metrics import f1_score
from transformers import (AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding,
                          Trainer, TrainerCallback, TrainingArguments, set_seed)

from nabiz.analiz import INCE_AYARLI_MODEL
from nabiz.veri import kucuk_harf

TOHUM = 42
TEMEL_MODEL = "dbmdz/bert-base-turkish-cased"
VERI_SETI = "maydogan/Turkish_SentimentAnalysis_TRSAv1"
TEST_DOSYASI = Path(__file__).resolve().parent / "test.csv"

ETIKETLER = ["olumsuz", "nötr", "olumlu"]
CEVIRI = {"Negative": 0, "Neutral": 1, "Positive": 2}

# Yorumda giyim ya da ev tekstili geçtiğini gösteren kelimeler
GIYIM = (r"\b(?:kumaş|elbise|gömle|pantolon|tişört|beden|kalıb|nevresim|dikiş|tayt|kazak|giy"
         r"|düğme|fermuar|etek|bluz|mont\b|astar|kol(?:u|ları)\b|dar\b|bol\b)")

# Kozmetik kelimesi -> yerine gelebilecek giyim ve ev tekstili kelimeleri
GIYDIRME = [
    (r"\bkokusu\w*", ["kumaşı", "dikişi", "kalıbı", "rengi", "deseni", "dokusu", "duruşu", "bedeni"]),
    (r"\b(?:krem|serum|ruj|maskara|parfüm|şampuan|rimel|fondöten|tonik|maske)\w*",
     ["elbise", "gömlek", "tişört", "nevresim", "pantolon", "kazak", "hırka", "tayt", "pike", "yastık kılıfı"]),
    (r"\b(?:cildi|cildim|saçı|saçım|yüzüm)\w*", ["üzerimde", "bedenime", "yatağıma", "vücuduma"]),
    (r"\b(?:kullanıyorum|kullandım|sürdüm)\b", ["giydim", "giyiyorum", "yıkadım", "serdim"]),
    (r"\bürünü\b", ["elbiseyi", "takımı", "gömleği"]),
    (r"\bürün\b", ["elbise", "kumaş", "tişört", "nevresim", "hırka"]),
]
# Değiştirilecek kelimesi olmayan kısa yorumların başına eklenecek kelimeler
BASA_EKLENECEK = ["Kumaşı", "Dikişi", "Kalıbı", "Rengi", "Deseni", "Dokusu", "Duruşu", "Bedeni", "Kolları",
                  "Beli", "Boyu", "Yakası", "Astarı", "Düğmeleri", "Fermuarı", "Lastiği", "Baskısı", "Askıları",
                  "Modeli", "Elbise", "Gömlek", "Tişört", "Nevresim", "Pantolon", "Kazak", "Hırka", "Tayt",
                  "Pike", "Çarşaf", "Bluz"]
KISA_YORUM = 90  # harf; uzun yorumun başına kelime eklemek anlamını bozar

# Sayılar kısa denemelerle seçildi: giyimde üç duygu birbirine yakın sayıda olsun.
GIYDIRILECEK = {2: 12000, 1: 9000, 0: 5000}  # duygu -> eklenecek giydirilmiş yorum
GERCEK_OLUMSUZ_GIYIM = 3000                  # yaklaşık 6 bin yorumdan eğitimde kalacak olan


def veriyi_ayir():
    """Veriyi %80 eğitim, %10 doğrulama, %10 test olarak ayırır; test kümesini kaydeder."""
    tablo = load_dataset(VERI_SETI)["train"].to_pandas()
    tablo["metin"] = tablo["review"].astype(str).str.split().str.join(" ")
    # Aynı yorum hem eğitimde hem testte olmasın
    tablo = tablo[tablo["metin"] != ""].drop_duplicates("metin")
    tablo["etiket"] = tablo["score"].map(CEVIRI)
    tablo = tablo[["metin", "etiket"]].sample(frac=1, random_state=TOHUM).reset_index(drop=True)

    onda_bir = len(tablo) // 10
    test, dogrulama, egitim = tablo[:onda_bir], tablo[onda_bir:2 * onda_bir], tablo[2 * onda_bir:]
    kayit = test.assign(etiket=test["etiket"].map(lambda no: ETIKETLER[no]))
    kayit.to_csv(TEST_DOSYASI, index=False, encoding="utf-8-sig")
    return egitim, dogrulama


def giydir(metin):
    """Kozmetik kelimelerini giyim kelimeleriyle değiştirir; değişecek kelime yoksa None."""
    degisen = 0
    for desen, kelimeler in GIYDIRME:
        metin, adet = re.subn(desen, lambda _: random.choice(kelimeler), metin, flags=re.IGNORECASE)
        degisen += adet
    return metin if degisen else None


def basina_ekle(metin):
    """Yorumun başına giyim kelimesi ekler: "Çok güzel" -> "Kumaşı çok güzel"."""
    return random.choice(BASA_EKLENECEK) + " " + kucuk_harf(metin[0]) + metin[1:]


def giyim_mi(tablo):
    """Her yorum için: içinde giyim ya da ev tekstili kelimesi geçiyor mu?"""
    return tablo["metin"].map(kucuk_harf).str.contains(GIYIM)


def giydirilmis_ornekler(tablo, adetler):
    """Giyim geçmeyen yorumlardan, her duygu için istenen sayıda giydirilmiş kopya üretir.

    Yarısında kelime değiştirilir, yarısında kısa yorumun başına kelime eklenir.
    """
    giyimsiz = tablo[~giyim_mi(tablo)]
    parcalar = []
    for etiket, adet in adetler.items():
        adaylar = giyimsiz[giyimsiz["etiket"] == etiket]
        degismis = adaylar.assign(metin=adaylar["metin"].map(giydir)).dropna().head(adet // 2)
        kalan = adaylar.drop(degismis.index)
        kisalar = kalan[kalan["metin"].str.len() < KISA_YORUM].head(adet - len(degismis))
        parcalar += [degismis, kisalar.assign(metin=kisalar["metin"].map(basina_ekle))]
    return pd.concat(parcalar)


def olumsuz_giyimi_azalt(tablo):
    """Olumsuz giyim yorumlarından yalnızca GERCEK_OLUMSUZ_GIYIM kadarını bırakır."""
    olumsuzlar = tablo[giyim_mi(tablo) & (tablo["etiket"] == 0)]
    return tablo.drop(olumsuzlar.index[GERCEK_OLUMSUZ_GIYIM:])


class Yorumlar(torch.utils.data.Dataset):
    """Metinleri modelin anlayacağı sayılara çevirip sırayla verir."""

    def __init__(self, tablo, parcalayici):
        self.girdiler = parcalayici(tablo["metin"].tolist(), truncation=True, max_length=128)
        self.etiketler = tablo["etiket"].tolist()

    def __len__(self):
        return len(self.etiketler)

    def __getitem__(self, no):
        satir = {alan: degerler[no] for alan, degerler in self.girdiler.items()}
        satir["labels"] = self.etiketler[no]
        return satir


class SureTahmini(TrainerCallback):
    """200. adımda toplam eğitim süresini tahmin edip yazar."""

    def on_train_begin(self, ayarlar, durum, kontrol, **_):
        self.baslangic = time.time()

    def on_step_end(self, ayarlar, durum, kontrol, **_):
        if durum.global_step == 200:
            toplam = (time.time() - self.baslangic) / 200 * durum.max_steps / 60
            print(f"200 adım tamam. Tahmini toplam süre: {toplam:.0f} dakika ({durum.max_steps} adım)", flush=True)


def basari(sonuc):
    """Makro F1: üç duygunun F1 puanlarının ortalaması."""
    return {"makro_f1": f1_score(sonuc.label_ids, sonuc.predictions.argmax(-1), average="macro")}


def egit(deneme=False):
    set_seed(TOHUM)
    egitim, dogrulama = veriyi_ayir()
    ek = giydirilmis_ornekler(egitim, GIYDIRILECEK)
    # Giyimdeki başarıyı izlemek için doğrulama kümesinden de giydirilmiş örnek hazırla
    giyim_dogrulama = giydirilmis_ornekler(dogrulama, {2: 500, 1: 500, 0: 500})
    egitim = pd.concat([olumsuz_giyimi_azalt(egitim), ek]).sample(frac=1, random_state=TOHUM)
    print(f"Eğitim {len(egitim)} (giydirilmiş {len(ek)}), doğrulama {len(dogrulama)}", flush=True)
    if deneme:  # giyim örnekleri daha yoğun küçük bir küme
        egitim = pd.concat([egitim.head(4000), ek.sample(1600, random_state=TOHUM)]).sample(frac=1, random_state=1)
        dogrulama = dogrulama.head(1500)

    parcalayici = AutoTokenizer.from_pretrained(TEMEL_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(
        TEMEL_MODEL, num_labels=3, id2label=dict(enumerate(ETIKETLER)),
        label2id={ad: no for no, ad in enumerate(ETIKETLER)},
    )

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as ara_kayit:
        ayarlar = TrainingArguments(
            output_dir=ara_kayit,
            num_train_epochs=1 if deneme else 2,
            per_device_train_batch_size=16,
            per_device_eval_batch_size=64,
            learning_rate=2e-5,
            warmup_steps=30 if deneme else 500,
            weight_decay=0.01,
            fp16=torch.cuda.is_available(),          # yarım hassasiyet: daha az bellek, daha hızlı
            train_sampling_strategy="group_by_length",  # benzer uzunluklar aynı grupta: daha hızlı
            eval_strategy="epoch",                   # her tur sonunda doğrulama
            save_strategy="no" if deneme else "epoch",
            save_total_limit=1,
            load_best_model_at_end=not deneme,       # en iyi turu seç
            metric_for_best_model="genel_makro_f1",
            logging_steps=500,
            disable_tqdm=True,
            report_to="none",
            seed=TOHUM,
        )
        egitici = Trainer(
            model=model, args=ayarlar, train_dataset=Yorumlar(egitim, parcalayici),
            eval_dataset={"genel": Yorumlar(dogrulama, parcalayici),
                          "giyim": Yorumlar(giyim_dogrulama, parcalayici)},
            data_collator=DataCollatorWithPadding(parcalayici),
            compute_metrics=basari, callbacks=[SureTahmini()],
        )
        egitici.train()
        if not deneme:
            egitici.save_model(str(INCE_AYARLI_MODEL))
            parcalayici.save_pretrained(str(INCE_AYARLI_MODEL))
            print(f"Model kaydedildi: {INCE_AYARLI_MODEL}", flush=True)
    return egitici


if __name__ == "__main__":
    egit(deneme="--deneme" in sys.argv)
