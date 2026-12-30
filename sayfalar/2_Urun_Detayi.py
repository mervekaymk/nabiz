"""Ürün detayı: hangi konuda ne deniyor, bulgu hangi yorumlara dayanıyor?"""

import html
import json

import plotly.graph_objects as go
import streamlit as st

from nabiz import geri_bildirim, hesap, veri

KIRMIZI, MAVI, YAZI = "#d64a49", "#2370cd", "#191919"
DONEMLER = {"Son 7 gün": 7, "Son 30 gün": 30, "Tüm dönem": None}
DUYGULAR = ["olumlu", "nötr", "olumsuz"]
TUM_KONULAR = hesap.KONULAR + [geri_bildirim.DIGER]
ORNEK_SAYISI = 3


def konu_grafigi(sayilar):
    """Her konu için olumsuz ve diğer yorumların sayısı (yatay çubuk)."""
    sayilar = sayilar[::-1]  # plotly ilk satırı en alta koyar
    konular = [konu for konu, _, _ in sayilar]
    sekil = go.Figure()
    for ad, renk, adetler in [
        ("Olumsuz", KIRMIZI, [olumsuz for _, olumsuz, _ in sayilar]),
        ("Olumlu ya da nötr", MAVI, [gecen - olumsuz for _, olumsuz, gecen in sayilar]),
    ]:
        sekil.add_bar(
            y=konular, x=adetler, name=ad, orientation="h", width=0.55,
            marker=dict(color=renk, line=dict(color="white", width=2)),
            text=[adet or "" for adet in adetler], textposition="inside", insidetextanchor="middle",
            textangle=0, textfont_color="white", hovertemplate="%{y}<br>" + ad + ": %{x} yorum<extra></extra>",
        )
    sekil.update_layout(
        barmode="stack", height=90 + 42 * len(konular), margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Source Sans, sans-serif", size=14, color=YAZI),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal"),
    )
    sekil.update_xaxes(visible=False)  # sayılar çubukların içinde yazıyor
    sekil.update_yaxes(automargin=True, ticksuffix="  ")
    st.plotly_chart(sekil, theme=None, config={"displayModeBar": False})


def vurgula(metin, kelimeler):
    """Eşleşen kelimeleri sarıyla işaretler. Yorum metni güvenli hâle getirilir (html.escape)."""
    parcalar, son = [], 0
    for kelime in kelimeler:  # kelimeler yorumdaki sırayla ve yazılışıyla saklanıyor
        yer = metin.find(kelime, son)
        if yer < 0:
            continue
        parcalar.append(html.escape(metin[son:yer]) + f"<mark style='background:#ffe9a8'>{html.escape(kelime)}</mark>")
        son = yer + len(kelime)
    return "".join(parcalar) + html.escape(metin[son:])


@st.dialog("Sınıflandırmayı düzelt")
def duzeltme_penceresi(yorum):
    """Satıcının doğru duygu ve konuları seçtiği pencere."""
    st.write("Yorum:")
    st.text(yorum.yorum_metni)
    duygu = st.radio("Doğru duygu", DUYGULAR, index=DUYGULAR.index(yorum.duygu), horizontal=True)
    konular = st.multiselect("Yorumda geçen konular", TUM_KONULAR, default=yorum.konular, placeholder="Konu seçin")
    olumsuz = st.multiselect("Bunlardan şikâyet edilenler", TUM_KONULAR, default=yorum.olumsuz_konular,
                             placeholder="Şikâyet yok")
    if st.button("Düzeltmeyi kaydet", type="primary"):
        geri_bildirim.kaydet(yorum.yorum_id, yorum.yorum_metni, duygu, konular, olumsuz)
        st.rerun()


def yorum_goster(yorum, konu):
    """Bir kaynak yorumu, bilgilerini ve düzeltme düğmesini gösterir."""
    sol, sag = st.columns([5, 2], vertical_alignment="center")
    kelimeler = json.loads(yorum.eslesen_kelimeler).get(konu, [])
    sol.html(f"<div style='font-size:1rem'>{vurgula(yorum.yorum_metni, kelimeler)}</div>")
    bilgi = f"{hesap.tarih_yaz(yorum.tarih)} · {yorum.pazaryeri} · {yorum.puan} yıldız · {yorum.duygu}"
    sol.caption(bilgi + (" · **düzeltildi**" if yorum.duzeltildi else ""))
    if sag.button("Sınıflandırma yanlış", key=f"yanlis-{konu}-{yorum.yorum_id}", type="tertiary"):
        duzeltme_penceresi(yorum)
    if yorum.duzeltildi and sag.button("Düzeltmeyi geri al", key=f"geri-{konu}-{yorum.yorum_id}", type="tertiary"):
        geri_bildirim.geri_al(yorum.yorum_id)
        st.rerun()


def konu_bolumu(tablo, konu, olumsuz, gecen):
    """Bir konunun özeti ve dayandığı yorumlar; şikâyetler ve yeni yorumlar önce gelir."""
    ilgili = tablo[[konu in konular for konular in tablo["konular"]]]
    ilgili = ilgili.assign(sikayet=[konu in konular for konular in ilgili["olumsuz_konular"]])
    ilgili = ilgili.sort_values(["sikayet", "tarih"], ascending=False)

    with st.expander(f"**{konu}**: {gecen} yorum, {olumsuz} olumsuz", expanded=olumsuz > 0, key=f"konu-{konu}"):
        if konu in hesap.KONULAR:
            st.caption(f"Dönemdeki {len(tablo)} yorumun {hesap.yuzde(hesap.oran(olumsuz, len(tablo)))} kadarı "
                       "bu konuda olumsuz.")
        hepsi = gecen > ORNEK_SAYISI and st.toggle(f"{gecen} yorumun hepsini göster", key=f"hepsi-{konu}")
        if not hepsi:  # ilk 3 örnek + satıcının düzelttikleri (geri alabilsin diye)
            ilk_uc = ilgili["yorum_id"].isin(ilgili["yorum_id"].head(ORNEK_SAYISI))
            ilgili = ilgili[ilk_uc | ilgili["duzeltildi"]]
        for yorum in ilgili.itertuples():
            yorum_goster(yorum, konu)


# ---------- Sayfa ----------

st.title("Ürün Detayı")
st.write("Müşteriler bu ürünün nesinden şikâyetçi?")
tablo = hesap.verileri_birlestir()
if tablo is None:
    st.info("Henüz analiz edilmiş yorum yok. Ana sayfadan bir ürün linki, örnek mağaza ya da dosya açın.")
    st.stop()

sol, sag = st.columns([2, 1])
urunler = sorted(tablo["urun_adi"].unique())
# Panodaki uyarıdan gelindiyse o ürün seçili açılır
istenen = st.session_state.pop("incelenecek_urun", None)
if istenen in urunler:
    st.session_state["detay_urun"] = istenen
elif st.session_state.get("detay_urun") not in urunler:
    st.session_state["detay_urun"] = urunler[0]
urun = sol.selectbox("Ürün", urunler, key="detay_urun")
gun = DONEMLER[sag.selectbox("Dönem", list(DONEMLER), index=1 if veri.demo_mu(tablo) else 2)]

# "Son 7 gün" bütün mağazanın son yorum tarihine göre sayılır; panoyla aynı dönem olsun diye
secilen = tablo if gun is None else hesap.son_gunler(tablo, gun)
secilen = secilen[secilen["urun_adi"] == urun]
if secilen.empty:
    st.info("Bu ürünün seçilen dönemde yorumu yok. Daha uzun bir dönem seçin.")
    st.stop()

olumsuz_yorum = int((secilen["duygu"] == "olumsuz").sum())
kutular = st.columns(3)
kutular[0].metric("Yorum", len(secilen))
kutular[1].metric("Olumsuz oran", hesap.yuzde(hesap.oran(olumsuz_yorum, len(secilen))))
kutular[2].metric("Ortalama puan", f"{secilen['puan'].mean():.1f}".replace(".", ","))

# En çok şikâyet edilen konu en üstte
sayilar = [(konu, *hesap.konu_sayilari(secilen, konu)[:2]) for konu in TUM_KONULAR]
sayilar = sorted([satir for satir in sayilar if satir[2]], key=lambda satir: (satir[1], satir[2]), reverse=True)

st.subheader("Konulara göre yorumlar")
konu_grafigi(sayilar)

st.subheader("Kaynak yorumlar")
st.caption("Konuyu belirleyen kelimeler işaretlidir. Yanlış sınıflandırılmış bir yorumu düzeltebilirsiniz; "
           "düzeltmeniz bütün ekranlara yansır.")
for konu, olumsuz, gecen in sayilar:
    konu_bolumu(secilen, konu, olumsuz, gecen)
