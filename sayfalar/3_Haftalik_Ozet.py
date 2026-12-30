"""Haftalık özet: bu hafta neyi düzeltmeliyim, düzelttiğim işe yaradı mı?"""

from datetime import date, timedelta

import plotly.graph_objects as go
import streamlit as st

from nabiz import aksiyon, dil_modeli, hesap, ozet, veri

LACIVERT, YAZI, SOLUK_YAZI, IZGARA = "#1f3a6e", "#191919", "#666666", "#e6e9ef"


@st.cache_data(show_spinner="Cümleler yazılıyor...")
def dogal_cumleler(bulgular):
    """Aynı özet için dil modeline bir kez sorulur."""
    return dil_modeli.dogallastir(bulgular)


def bulgu_goster(no, bulgu, ilk_gun, bugun):
    """Bir bulgu: cümle, kaynak yorumlar, önerilen aksiyon ve 'Yapıldı' kutusu."""
    urun, konu = bulgu["urun_adi"], bulgu["konu"]
    with st.container(border=True):
        st.markdown(f"**{no}. {bulgu['cumle']}**")
        if bulgu["kelimeler"]:
            st.caption("Şikâyetlerde en sık geçen kelimeler: " + ", ".join(bulgu["kelimeler"]))
        for yorum in bulgu["yorumlar"]:
            st.text(f"“{yorum['yorum_metni']}”  ({hesap.tarih_yaz(yorum['tarih'])}, {yorum['puan']} yıldız)")
        st.info(f"**Öneri:** {bulgu['aksiyon']}")

        yapilmis = aksiyon.yapildi_mi(urun, konu, ilk_gun)
        secim = st.checkbox("Yapıldı", value=yapilmis, key=f"yapildi-{urun}-{konu}-{ilk_gun}")
        if secim != yapilmis:
            if secim:
                aksiyon.isaretle(urun, konu, bulgu["aksiyon"], bugun)
            else:
                aksiyon.isareti_kaldir(urun, konu, ilk_gun)
            st.rerun()


def etki_grafigi(haftalik, aksiyon_gunu):
    """Haftalık olumsuz oran; aksiyon günü dikey çizgiyle gösterilir."""
    # Noktalar haftanın ortasına konur; aksiyon çizgisi böylece doğru tarafta kalır
    gunler = [hafta + timedelta(days=3) for hafta in haftalik["hafta"]]
    ipucu = [f"<b>{hesap.tarih_yaz(h.hafta)} haftası</b><br>{h.toplam} yorumun {h.olumsuz} tanesi olumsuz "
             f"({hesap.yuzde(h.oran)})" for h in haftalik.itertuples()]
    sekil = go.Figure(go.Scatter(
        x=gunler, y=haftalik["oran"], mode="lines+markers", cliponaxis=False, line=dict(color=LACIVERT, width=2),
        marker=dict(size=8), customdata=ipucu, hovertemplate="%{customdata}<extra></extra>",
    ))
    sekil.add_shape(type="line", x0=aksiyon_gunu, x1=aksiyon_gunu, y0=0, y1=1, yref="paper",
                    line=dict(color=SOLUK_YAZI, width=2, dash="dash"))
    sekil.add_annotation(x=aksiyon_gunu, y=1, yref="paper", text=f"Aksiyon: {hesap.tarih_yaz(aksiyon_gunu)}",
                         showarrow=False, xanchor="left", yanchor="top", xshift=6, font_color=SOLUK_YAZI)
    tavan = max(0.2, haftalik["oran"].max() * 1.25)
    adimlar = [adim / 10 for adim in range(0, 11, 1 if tavan <= 0.5 else 2) if adim / 10 <= tavan]
    sekil.update_yaxes(range=[0, tavan], tickvals=adimlar, ticktext=[hesap.yuzde(a) for a in adimlar],
                       gridcolor=IZGARA, zeroline=False, automargin=True, title="Olumsuz oran")
    sekil.update_xaxes(tickvals=gunler, ticktext=[hesap.tarih_yaz(hafta) for hafta in haftalik["hafta"]],
                       showgrid=False, automargin=True, title="Haftanın ilk günü", color=SOLUK_YAZI)
    sekil.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="white", plot_bgcolor="white",
                        font=dict(family="Source Sans, sans-serif", size=14, color=YAZI),
                        hoverlabel=dict(bgcolor="white", font_color=YAZI, bordercolor=IZGARA))
    st.plotly_chart(sekil, theme=None, config={"displayModeBar": False})


def etki_bolumu(tablo):
    """Aksiyon alınan her ürün-konu için önceki ve sonraki oran."""
    st.header("Etki")
    kayitlar = [k for k in aksiyon.oku() if k["urun_adi"] in set(tablo["urun_adi"])]
    if not kayitlar:
        st.info("Bir öneriyi \"Yapıldı\" olarak işaretlediğinizde etkisini burada izleyebilirsiniz.")
        return
    for kayit in kayitlar:
        etki = aksiyon.etki(tablo, kayit)
        gun = date.fromisoformat(kayit["tarih"])
        with st.container(border=True):
            st.markdown(f"**{kayit['urun_adi']} · {kayit['konu']}**")
            st.caption(f"{hesap.tarih_yaz(gun)}: {kayit['aksiyon']}")
            if not etki["sonra"][2]:
                st.write("Aksiyondan sonra henüz yorum gelmedi. Yeni yorumlar geldikçe etkisi burada görünecek.")
                continue
            kutular = st.columns(2)
            for kutu, ad, (olumsuz, _, toplam) in [(kutular[0], "Aksiyondan önce", etki["once"]),
                                                   (kutular[1], "Aksiyondan sonra", etki["sonra"])]:
                kutu.metric(ad, hesap.yuzde(hesap.oran(olumsuz, toplam)))
                kutu.caption(f"{toplam} yorumun {olumsuz} tanesi olumsuz")
            etki_grafigi(etki["haftalik"], gun)
    st.caption("Grafik değişimi gösterir; değişimin tek nedeninin bu aksiyon olduğunu kanıtlamaz.")


# ---------- Sayfa ----------

st.title("Haftalık Özet")
st.write("Bu hafta neyi düzeltmeliyim?")
tablo = hesap.verileri_birlestir()
if tablo is None:
    st.info("Henüz analiz edilmiş yorum yok. Ana sayfadan bir ürün linki, örnek mağaza ya da dosya açın.")
    st.stop()

bugun = hesap.bugun(tablo)
son_gun = st.selectbox(
    "Hafta", ozet.haftalar(tablo),
    format_func=lambda gun: f"{hesap.tarih_yaz(gun - timedelta(days=gun.weekday()))} – {hesap.tarih_yaz(gun)}",
)
ilk_gun = son_gun - timedelta(days=ozet.YENI_GUN - 1)
bulgular = ozet.bulgulari_hesapla(tablo, son_gun)

if bulgular and dil_modeli.anahtar_var():
    if st.toggle("Cümleleri yapay zekâyla daha doğal yaz", help="Yalnızca maskelenmiş yorumlar ve hesaplanmış "
                 "sayılar gönderilir. Sayısı değişen cümle kullanılmaz."):
        cumleler, hata = dogal_cumleler(bulgular)
        bulgular = [{**bulgu, "cumle": cumle} for bulgu, cumle in zip(bulgular, cumleler)]
        if hata:
            st.warning(hata)

st.header(ozet.baslik_yaz(bulgular))
ozet_sekmesi, eposta_sekmesi = st.tabs(["Yapılacaklar", "E-posta görünümü"])
with ozet_sekmesi:
    if not bulgular:
        st.write("Seçilen haftada en az 3 şikâyet alan bir konu bulunamadı.")
    else:
        st.caption(f"Son {ozet.YENI_GUN} gün, önceki {ozet.ESKI_GUN} günle karşılaştırılır. Şikâyeti çok olan ve "
                   "hızlı artan konular önce gelir.")
    for no, bulgu in enumerate(bulgular, start=1):
        bulgu_goster(no, bulgu, ilk_gun, bugun)
with eposta_sekmesi:
    temsili = veri.demo_mu(tablo)
    st.html(ozet.eposta_html(bulgular, son_gun, temsili))
    st.download_button("HTML olarak indir", ozet.eposta_dosyasi(bulgular, son_gun, temsili),
                       file_name=f"nabiz-ozet-{son_gun.isoformat()}.html", mime="text/html")

etki_bolumu(tablo)
