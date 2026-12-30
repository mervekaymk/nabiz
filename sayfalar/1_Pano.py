"""Mağaza panosu: hangi üründe, hangi konuda sorun var?"""

from datetime import timedelta

import plotly.graph_objects as go
import streamlit as st

from nabiz import hesap, uyari, veri

LACIVERT = "#1f3a6e"
YAZI, SOLUK_YAZI, IZGARA = "#191919", "#666666", "#e6e9ef"
# Tek renk, açıktan koyuya: koyu kırmızı = daha çok olumsuz yorum
KIRMIZILAR = [[0.0, "#fdf3f2"], [0.25, "#f6c1bd"], [0.5, "#ea8580"], [0.75, "#d64a49"], [1.0, "#a81f24"]]


def grafik_goster(sekil, yukseklik):
    """Grafiklerin ortak görünümünü ayarlar ve ekrana koyar."""
    sekil.update_layout(
        height=yukseklik, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Source Sans, sans-serif", size=14, color=YAZI),
        hoverlabel=dict(bgcolor="white", font_color=YAZI, bordercolor=IZGARA),
    )
    # Uzun ürün ve konu adları kesilmesin diye kenar boşluğu yazıya göre açılır
    sekil.update_xaxes(automargin=True)
    sekil.update_yaxes(automargin=True)
    st.plotly_chart(sekil, theme=None, config={"displayModeBar": False})


def uyari_seridi(uyarilar):
    """Panonun en üstündeki kırmızı şerit: ürün, konu, eski oran -> yeni oran, yorum sayısı."""
    if uyarilar.empty:
        st.caption("Son 7 günde ani artış gösteren konu yok.")
        return
    for u in uyarilar.itertuples():
        sol, sag = st.columns([7, 1], vertical_alignment="center")
        yildiz = "\\*" if u.yeni_urun else ""
        sol.error(f"**{u.urun_adi} · {u.konu}:** {hesap.yuzde(u.eski_oran)}{yildiz} → **{hesap.yuzde(u.yeni_oran)}** "
                  f"({u.toplam} yorumun {u.olumsuz} tanesi)", icon=":material/warning:")
        if sag.button("İncele", key=f"incele-{u.urun_adi}-{u.konu}"):
            st.session_state["incelenecek_urun"] = u.urun_adi
            st.switch_page("sayfalar/2_Urun_Detayi.py")
    st.caption("Olumsuz oran: önceki 30 gün → son 7 gün."
               + (" \\* Yeni ürün: önceki oran yerine mağaza ortalaması." if uyarilar["yeni_urun"].any() else ""))


def isi_haritasi(tablo):
    """Ürün x konu ısı haritası; en sorunlu ürün en üstte."""
    sayilar = hesap.urun_konu_tablosu(tablo)
    oranlar = sayilar.pivot(index="urun_adi", columns="konu", values="oran")[hesap.KONULAR]
    # plotly ilk satırı en alta koyar; bu yüzden küçükten büyüğe sıralıyoruz
    oranlar = oranlar.loc[oranlar.max(axis=1).sort_values().index]

    bilgi = {(s.urun_adi, s.konu): s for s in sayilar.itertuples()}
    ipucu = [[f"<b>{urun}</b><br>{konu}<br>{bilgi[urun, konu].toplam} yorumun {bilgi[urun, konu].olumsuz} tanesi "
              f"bu konuda olumsuz ({hesap.yuzde(bilgi[urun, konu].oran)})<br>"
              f"Bu konudan söz eden: {bilgi[urun, konu].gecen} yorum"
              for konu in oranlar.columns] for urun in oranlar.index]
    yazilar = [[hesap.yuzde(deger) if deger else "" for deger in satir] for satir in oranlar.values]

    # Konu adı iki satıra bölünür; ürün adının yanına yorum sayısı yazılır (az yorum = az kanıt)
    konu_adlari = [konu.replace("-", "-<br>").replace(" ", "<br>") for konu in oranlar.columns]
    urun_adlari = [f"{urun} ({bilgi[urun, hesap.KONULAR[0]].toplam})" for urun in oranlar.index]

    sekil = go.Figure(go.Heatmap(
        z=oranlar.values, x=konu_adlari, y=urun_adlari,
        text=yazilar, texttemplate="%{text}", customdata=ipucu, hovertemplate="%{customdata}<extra></extra>",
        colorscale=KIRMIZILAR, zmin=0, zmax=0.40, xgap=2, ygap=2,
        showscale=False,  # yüzdeler hücrelerde yazdığı için ayrıca renk ölçeği gerekmiyor
    ))
    sekil.update_xaxes(side="top", showgrid=False, ticks="", tickangle=0, tickfont_size=13)
    sekil.update_yaxes(showgrid=False, ticks="", ticksuffix="  ")
    grafik_goster(sekil, 90 + 44 * len(oranlar))


def haftalik_grafik(tablo):
    """Seçilen ürünün hafta hafta olumsuz yorum oranı."""
    haftalar = hesap.haftalik_oran(tablo)
    ipucu = [f"<b>{hesap.tarih_yaz(h.hafta)} haftası</b><br>{h.toplam} yorumun {h.olumsuz} tanesi olumsuz "
             f"({hesap.yuzde(h.oran)})" for h in haftalar.itertuples()]
    sekil = go.Figure(go.Scatter(
        x=[hesap.tarih_yaz(hafta) for hafta in haftalar["hafta"]], y=haftalar["oran"],
        mode="lines+markers", cliponaxis=False, line=dict(color=LACIVERT, width=2), marker=dict(size=8),
        customdata=ipucu, hovertemplate="%{customdata}<extra></extra>",
    ))
    tavan = max(0.2, haftalar["oran"].max() * 1.15)
    adimlar = [adim / 10 for adim in range(0, 11, 1 if tavan <= 0.5 else 2) if adim / 10 <= tavan]
    sekil.update_yaxes(range=[0, tavan], tickvals=adimlar, ticktext=[hesap.yuzde(a) for a in adimlar],
                       gridcolor=IZGARA, zeroline=False, title="Olumsuz yorum oranı")
    sekil.update_xaxes(type="category", showgrid=False, title="Haftanın ilk günü", color=SOLUK_YAZI)
    grafik_goster(sekil, 320)


def yorum_listesi(tablo):
    """Duygu ve konuya göre süzülebilen yorum listesi."""
    sol, sag = st.columns(2)
    duygular = sol.multiselect("Duygu", ["olumlu", "nötr", "olumsuz"], placeholder="Tümü")
    konular = sag.multiselect("Konu", hesap.KONULAR + ["diğer"], placeholder="Tümü")
    if duygular:
        tablo = tablo[tablo["duygu"].isin(duygular)]
    if konular:
        tablo = tablo[[bool(set(konular) & set(liste)) for liste in tablo["konular"]]]

    st.caption(f"{len(tablo)} yorum")
    liste = tablo.sort_values("tarih", ascending=False)
    liste = liste.assign(konular=liste["konular"].map(", ".join))
    st.dataframe(
        liste[["tarih", "urun_adi", "yorum_metni", "puan", "duygu", "konular"]],
        column_config={
            "tarih": st.column_config.DateColumn("Tarih", format="DD.MM.YYYY"), "urun_adi": "Ürün", "puan": "Puan",
            "duygu": "Duygu", "konular": "Konular", "yorum_metni": st.column_config.TextColumn("Yorum", width="large"),
        },
        hide_index=True,
    )


# ---------- Sayfa ----------

st.title("Mağaza Panosu")
st.write("Hangi ürün acil ilgi istiyor?")
tablo = hesap.verileri_birlestir()
if tablo is None:
    st.info("Henüz analiz edilmiş yorum yok. Ana sayfadan bir ürün linki, örnek mağaza ya da dosya açın.")
    st.stop()

bugun, ilk_gun = hesap.bugun(tablo), tablo["tarih"].min()
uyarilar = uyari.uyarilari_bul(tablo, bugun)
uyari_seridi(uyarilar)

# Filtreler: aşağıdaki kutuları, ısı haritasını ve listeyi birlikte etkiler
f1, f2, f3 = st.expander("Filtrele: pazaryeri, kategori, tarih").columns([1, 1, 2])
pazaryeri = f1.multiselect("Pazaryeri", sorted(tablo["pazaryeri"].unique()), placeholder="Tümü")
kategori = f2.multiselect("Kategori", sorted(tablo["kategori"].unique()), placeholder="Tümü")
if ilk_gun < bugun:
    # Örnek mağazada son 30 gün. Linkten gelen yorumlar aylara yayıldığı için orada hepsi açılır;
    # yoksa son günlerde yorum almayan ürün panoda hiç görünmez.
    varsayilan = (max(ilk_gun, bugun - timedelta(days=29)) if veri.demo_mu(tablo) else ilk_gun, bugun)
    baslangic, bitis = f3.slider("Tarih aralığı", ilk_gun, bugun, varsayilan, format="DD.MM.YYYY")
else:
    baslangic = bitis = bugun

if pazaryeri:
    tablo = tablo[tablo["pazaryeri"].isin(pazaryeri)]
if kategori:
    tablo = tablo[tablo["kategori"].isin(kategori)]
secilen = hesap.donem(tablo, baslangic, bitis)
if secilen.empty:
    st.info("Bu filtrelere uyan yorum yok. Tarih aralığını genişletin ya da filtreleri kaldırın.")
    st.stop()

olumsuz = int((secilen["duygu"] == "olumsuz").sum())
bu_hafta = hesap.donem(tablo, bugun - timedelta(days=6), bugun)
kutular = st.columns(4)
kutular[0].metric("Toplam yorum", len(secilen), help="Seçilen tarih aralığında")
kutular[1].metric("Olumsuz oran", hesap.yuzde(hesap.oran(olumsuz, len(secilen))), help="Seçilen tarih aralığında")
kutular[2].metric("Bu hafta yeni", len(bu_hafta), help=f"{hesap.tarih_yaz(bugun)} dahil son 7 gün")
kutular[3].metric("Aktif uyarı", len(uyarilar), help="Bütün mağaza. Son 7 gün, önceki 30 günle karşılaştırılır")

st.subheader("Hangi üründe, hangi konuda sorun var?")
st.caption("Her hücre, ürünün seçilen dönemdeki yorumlarının yüzde kaçının o konuda olumsuz olduğunu gösterir. "
           "Ürün adının yanındaki sayı, o dönemdeki yorum sayısıdır.")
isi_haritasi(secilen)

st.subheader("Haftalık olumsuz yorum oranı")
urun = st.selectbox("Ürün", sorted(tablo["urun_adi"].unique()))
haftalik_grafik(tablo[tablo["urun_adi"] == urun])
st.caption("Bu grafik, tarih filtresinden bağımsız olarak bütün haftaları gösterir.")

with st.expander("Bütün yorumları listele"):
    yorum_listesi(secilen)
