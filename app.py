"""Nabız - başlangıç dosyası ve ana sayfa.

Uygulama buradan başlar: streamlit run app.py
Dosyanın sonundaki menü, pages/ klasöründeki sayfaları Türkçe adlarıyla listeler.
"""

import streamlit as st

# Sayfa ayarı tek yerde durur ve bütün sayfalar için geçerlidir.
st.set_page_config(page_title="Nabız", page_icon="💙", layout="wide")


def ana_sayfa():
    """Nabız'ı tanıtır ve veri yükleme alanını gösterir."""
    st.title("Nabız")
    st.subheader("Müşteri yorumlarını haftalık yapılacaklar listesine çevirir")
    st.write(
        "Nabız, Trendyol ve Hepsiburada mağazanızın Türkçe yorumlarını okur; "
        "her yorumu duygu ve konu bazında ayırır, olumsuz yorumlardaki ani artışı "
        "gösterir ve bu hafta neyi düzeltmeniz gerektiğini özetler."
    )

    st.divider()

    # Düğmeler Adım 3'te çalışır hâle gelecek. O zamana kadar kapalı duruyorlar
    # ki çalışıyormuş gibi görünmesinler.
    st.header("Veri yükleme")
    sol, sag = st.columns(2)

    with sol:
        st.markdown("**Demo verisi**")
        st.write("Temsilî yorumlarla uygulamayı hemen deneyin.")
        st.button("Demo verisini yükle", disabled=True)

    with sag:
        st.markdown("**Kendi dosyanız**")
        st.write("CSV ya da Excel dosyanızı yükleyin.")
        st.button("Dosya seç", disabled=True)

    st.info("Veri yükleme yakında açılacak.")


# Soldaki menü. Dosya adlarında Türkçe harf kullanmıyoruz (Windows'ta sorun
# çıkarabilir); ekranda görünecek adları burada veriyoruz.
menu = st.navigation([
    st.Page(ana_sayfa, title="Ana Sayfa", default=True),
    st.Page("pages/1_Pano.py", title="Pano"),
    st.Page("pages/2_Urun_Detayi.py", title="Ürün Detayı"),
    st.Page("pages/3_Haftalik_Ozet.py", title="Haftalık Özet"),
    st.Page("pages/4_Olcum.py", title="Ölçüm"),
])
menu.run()
