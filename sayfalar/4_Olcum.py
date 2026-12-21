"""Ölçüm: hedefler ve gerçek sonuçlar yan yana. Sayılar olcum/sonuc.json'dan okunur."""

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from nabiz import analiz, hesap

SONUC_DOSYASI = Path(__file__).resolve().parent.parent / "olcum" / "sonuc.json"
HEDEF_DUYGU, HEDEF_KONU, HEDEF_SANIYE = 0.80, 0.70, 120
DUYGULAR = ["olumsuz", "nötr", "olumlu"]
MAVILER = [[0.0, "#f3f6fb"], [0.5, "#84b9f3"], [1.0, "#1757ac"]]


def ondalik(sayi, basamak=2):
    """0.8353 -> '0,84'"""
    return f"{sayi:.{basamak}f}".replace(".", ",")


def olcut(kutu, ad, deger, hedef, tuttu, aciklama):
    """Bir ölçütün sonucu, hedefi ve durumu."""
    with kutu.container(border=True):
        st.metric(ad, deger)
        durum = {True: ":green[**✓ Hedef tuttu**]", False: ":red[**✗ Hedef tutmadı**]", None: "**Ölçülecek**"}[tuttu]
        st.markdown(f"Hedef: {hedef}  \n{durum}")
        st.caption(aciklama)


def karisiklik_matrisi(matris):
    """Satır: gerçek duygu, sütun: modelin tahmini. Renk, satır içindeki paydır."""
    paylar = [[adet / max(1, sum(satir)) for adet in satir] for satir in matris]
    yazilar = [[f"{adet}<br>%{100 * pay:.0f}" for adet, pay in zip(*ikili)] for ikili in zip(matris, paylar)]
    sekil = go.Figure(go.Heatmap(
        z=paylar, x=DUYGULAR, y=DUYGULAR, text=yazilar, texttemplate="%{text}", colorscale=MAVILER,
        zmin=0, zmax=1, xgap=2, ygap=2, showscale=False,
        hovertemplate="Gerçek: %{y}<br>Tahmin: %{x}<br>%{text}<extra></extra>",
    ))
    sekil.update_xaxes(side="top", title="Modelin tahmini", ticks="", automargin=True)
    sekil.update_yaxes(autorange="reversed", title="Gerçek duygu", ticks="", ticksuffix=" ", automargin=True)
    sekil.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="white", plot_bgcolor="white",
                        font=dict(family="Source Sans, sans-serif", size=14, color="#191919"))
    return sekil


# ---------- Sayfa ----------

st.title("Ölçüm")
if not SONUC_DOSYASI.exists():
    st.info("Henüz ölçüm yapılmadı. Ölçmek için: python -m olcum.olc")
    st.stop()
sonuc = json.loads(SONUC_DOSYASI.read_text(encoding="utf-8"))
modeller, hiz, konu_turlari = sonuc["modeller"], sonuc["hiz"], sonuc["konu"]
konu = konu_turlari[-1] if konu_turlari else None  # en son işaretlenen yorumların sonucu
bizim = modeller[0]
tarih = ".".join(reversed(sonuc["tarih"].split("-")))
test_sayisi = f"{sonuc['test_yorumu']:,}".replace(",", ".")
hiz_sayisi = f"{hiz['yorum']:,}".replace(",", ".")

olculmeyen = [ad for ad in hesap.KONULAR if konu and ad not in konu["konu_f1"]]  # yorumlarda hiç geçmeyen konular
guncel_liste = bool(konu) and konu["sozluk"] == analiz.sozluk_surumu()

st.header("Hedefler ve sonuçlar")
st.caption(f"Son ölçüm: {tarih}. Sonuçlar olduğu gibi yazılır; hedef tutmasa da değiştirilmez.")
kutular = st.columns(3)
f1 = bizim["test"]["makro_f1"]
olcut(kutular[0], "Duygu (makro F1)", ondalik(f1), "en az 0,80", f1 >= HEDEF_DUYGU,
      f"{bizim['ad']}, eğitimde kullanılmayan {test_sayisi} yorum")
if konu:
    olcut(kutular[1], "Konu (makro F1)", ondalik(konu["makro_f1"]), "en az 0,70", konu["makro_f1"] >= HEDEF_KONU,
          f"Elle etiketlenmiş {konu['yorum']} yorum, {len(konu['konu_f1'])} konu"
          + ("" if guncel_liste else "; önceki kelime listesiyle"))
else:
    olcut(kutular[1], "Konu (makro F1)", "–", "en az 0,70", None, "Elle etiketli küme bekleniyor")
olcut(kutular[2], f"{hiz_sayisi} yorumun süresi", f"{ondalik(hiz['saniye'], 1)} sn", "2 dakikadan kısa",
      hiz["saniye"] < HEDEF_SANIYE, f"Model yükleme dahil. {hiz['cihaz']}")

st.header("Duygu modelleri yan yana")
st.dataframe(
    pd.DataFrame([{
        "Model": m["ad"], "Makro F1": ondalik(m["test"]["makro_f1"]),
        **{f"F1 ({duygu})": ondalik(m["test"]["sinif_f1"][duygu]) for duygu in DUYGULAR},
    } for m in modeller]),
    hide_index=True,
)
st.caption(f"Test kümesi: TRSAv1 veri setinden ayrılan {test_sayisi} yorum. Hazır model de TRSAv1 ile eğitildiği için "
           "bu yorumları eğitimde görmüş olabilir; puanı olduğundan yüksek çıkabilir.")
for kutu, m in zip(st.columns(len(modeller)), modeller):
    kutu.markdown(f"**{m['ad']}**")
    kutu.plotly_chart(karisiklik_matrisi(m["test"]["matris"]), theme=None, config={"displayModeBar": False},
                      key=f"matris-{m['ad']}")

st.header("Giyim ve ev tekstili yorumlarında")
st.write("TRSAv1 ağırlıkla kozmetik yorumudur ve içindeki giyim yorumlarının neredeyse tamamı olumsuzdur. Bu yüzden "
         "genel puan, giyim satan bir mağazadaki başarıyı göstermez. Bunu iki ek kümeyle ölçtük.")
st.dataframe(
    pd.DataFrame([{
        "Model": m["ad"], "Demo yorumları (makro F1)": ondalik(m["demo"]["makro_f1"]),
        "Yanlılık testi (makro F1)": ondalik(m["yanlilik"]["makro_f1"]),
    } for m in modeller]),
    hide_index=True,
)
st.caption(f"Demo yorumları: {sonuc['demo_yorumu']} temsilî yorum; eğitimde kullanılmadı. Yanlılık testi: "
           f"\"Ceket çok güzel, bayıldım\" gibi {sonuc['yanlilik_cumlesi']} kalıp cümle. İki küme de gerçek müşteri "
           "yorumu değildir. Eğitim karışımı seçilirken bu iki sonuca da bakıldı; bu yüzden kesin ölçüm sayılmaz.")

if konu:
    st.header("Konu bazında sonuç")
    if len(konu_turlari) > 1:  # kelime listesi geliştirildikten sonra yeni yorumlarla yapılan ölçümler
        st.write("Ortalama puan: " + " → ".join(f"{k['tur']}. ölçüm: **{ondalik(k['makro_f1'])}** ({k['yorum']} yorum)" for k in konu_turlari)
                 + ". Her ölçüm farklı yorumlarla yapıldı.")
        ortak_sayi, puanlar = hesap.ortak_konu_puanlari(konu_turlari)
        if ortak_sayi < len(hesap.KONULAR):
            st.write(f"Bütün ölçümlerde bulunan {ortak_sayi} konuyla karşılaştırınca: "
                     + " → ".join(f"**{ondalik(puan)}**" for puan in puanlar) + ".")
    if not guncel_liste:
        st.info("Bu ölçümden sonra kelime listesi geliştirildi. Yeni liste, daha önce görmediği yorumlarla ölçülecek.")
    st.dataframe(pd.DataFrame([
        {"Konu": ad, "F1": ondalik(puan), "Konunun geçtiği yorum": konu["gecen_yorum"][ad]}
        for ad, puan in konu["konu_f1"].items()
    ]), hide_index=True)
    if olculmeyen:
        st.info(f"Ölçülemeyen konu: {', '.join(olculmeyen)}. Bu {konu['yorum']} yorumun hiçbirinde geçmedi; "
                "ortalamaya girmez.")
    st.caption("Yorumlar TRSAv1'in eğitimde kullanılmayan bölümünden seçildi ve elle işaretlendi. "
               "Az yorumda geçen konuların puanı birkaç yorumla çok değişebilir.")
