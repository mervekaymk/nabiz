"""Nabız - başlangıç dosyası ve ana sayfa.

Uygulama buradan başlar: streamlit run app.py
Dosyanın sonundaki menü, sayfalar/ klasöründeki sayfaları Türkçe adlarıyla listeler.
"""

import time

import streamlit as st

from nabiz import aksiyon, analiz, geri_bildirim, hesap, toplayici, veri

# Sayfa ayarı tek yerde durur ve bütün sayfalar için geçerlidir.
st.set_page_config(page_title="Nabız", page_icon="💙", layout="wide")

# Streamlit'in dosya yükleme kutusundaki yazılar İngilizce ve ayarla değişmiyor;
# bu yüzden asıl yazıyı gizleyip yerine Türkçesini yazdırıyoruz.
st.html("""
<style>
/* Sayfanın üstündeki geniş boşluğu azalt */
[data-testid="stMainBlockContainer"] { padding: 3rem 2.5rem; }
[data-testid="stFileUploaderDropzone"] [data-testid="stBaseButton-secondary"] p { font-size: 0; }
[data-testid="stFileUploaderDropzone"] [data-testid="stBaseButton-secondary"] p::after {
    content: "Dosya seç"; font-size: 1rem;
}
[data-testid="stFileUploaderDropzoneInstructions"] span { display: none; }
[data-testid="stFileUploaderDropzoneInstructions"]::after {
    content: "En fazla 200 MB • CSV, XLSX"; font-size: 0.875rem; opacity: 0.7;
}
</style>
""")


def temizle_ve_kaydet(ham, eslestirme):
    """Ham veriyi temizler, kaydeder ve raporu ekranda göstermek için saklar."""
    temiz, rapor = veri.yorumlari_temizle(ham, eslestirme)
    if temiz.empty:
        st.error("Bu dosyada kullanılabilir yorum bulunamadı. Tarih ve puan sütunlarını kontrol edin.")
        return
    veri.kaydet(temiz)
    st.session_state["rapor"] = rapor


def demo_verisini_yukle():
    """Demo verisini temizleyip kaydeder; aksiyon geçmişini demonun başlangıcına getirir."""
    with open(veri.DEMO_DOSYASI, "rb") as dosya:
        ham = veri.dosya_oku(dosya, veri.DEMO_DOSYASI.name)
    temizle_ve_kaydet(ham, veri.sutunlari_tahmin_et(ham.columns))
    aksiyon.demo_kaydini_yukle()


def demo_yukleme():
    """Tek tıkla demo verisini yükler."""
    st.markdown("**Demo verisi**")
    st.write("Temsilî yorumlarla uygulamayı hemen deneyin.")
    if st.button("Demo verisini yükle", type="primary"):
        demo_verisini_yukle()


@st.dialog("Demo modu")
def sifirlama_penceresi():
    """Sunumdan önce her şeyi demonun başlangıç hâline getirir. Silmeden önce onay ister."""
    st.write("Yüklediğiniz veri, analiz sonuçları, düzeltmeler ve \"Yapıldı\" işaretleri silinir; "
             "demo verisi yeniden yüklenir. Bu işlem geri alınamaz.")
    if st.button("Sıfırla ve demo verisini yükle", type="primary"):
        analiz.ANALIZ_DOSYASI.unlink(missing_ok=True)
        geri_bildirim.DOSYA.unlink(missing_ok=True)
        demo_verisini_yukle()
        st.switch_page(ana_sayfa_kaydi)


def kenar_cubugu():
    """Menünün altındaki demo modu düğmesi."""
    if st.sidebar.button("Demo modu: verileri sıfırla", help="Demo verisini baştan yükler"):
        sifirlama_penceresi()


def veri_notu():
    """Her sayfanın üstünde, gösterilen verinin ne olduğunu söyler."""
    tablo = veri.yorumlari_yukle()
    if tablo is None or veri.demo_mu(tablo):
        st.caption("Veriler temsilîdir; gerçek ürün ya da kişilere ait değildir.")
    else:
        st.caption("Yüklediğiniz veri gösteriliyor.")


def dosya_yukleme():
    """Kullanıcının dosyasını alır, sütunlarını eşleştirir ve yükler."""
    st.markdown("**Kendi dosyanız**")
    dosya = st.file_uploader("CSV ya da Excel (.xlsx) dosyası", type=["csv", "xlsx"])
    if dosya is None:
        return

    try:
        ham = veri.dosya_oku(dosya, dosya.name)
    except Exception:  # bozuk dosya, yanlış uzantı, boş dosya...
        st.error("Dosya okunamadı. Dosyanın bozuk olmadığından ve CSV ya da Excel olduğundan emin olun.")
        return

    # Sütunları tahmin et; kullanıcı yanlış tahmini listeden düzeltebilir.
    st.write("Dosyanızdaki sütunları eşleştirin. Yıldızlı alanlar zorunludur.")
    tahmin = veri.sutunlari_tahmin_et(ham.columns)
    secenekler = [None] + list(ham.columns)
    eslestirme = {}
    for alan, etiket in {**veri.ZORUNLU, **veri.ISTEGE_BAGLI}.items():
        eslestirme[alan] = st.selectbox(
            etiket + (" *" if alan in veri.ZORUNLU else ""),
            secenekler,
            index=secenekler.index(tahmin[alan]),
            format_func=lambda sutun: "Seçilmedi" if sutun is None else str(sutun),
            placeholder="Seçilmedi",
            key=f"{dosya.file_id}-{alan}",
        )

    secilenler = [sutun for sutun in eslestirme.values() if sutun]
    eksikler = [etiket for alan, etiket in veri.ZORUNLU.items() if not eslestirme[alan]]
    if eksikler:
        st.warning("Eşleştirilmesi gereken alanlar: " + ", ".join(eksikler))
    elif len(secilenler) != len(set(secilenler)):
        st.warning("Aynı sütunu iki alan için seçtiniz. Her alana farklı bir sütun seçin.")
    elif st.button("Temizle ve yükle", type="primary"):
        temizle_ve_kaydet(ham, eslestirme)


def linkten_toplama():
    """Trendyol ürün linklerinden yorum toplar; olmazsa önceki toplamayı kullandırır."""
    st.write("Trendyol ürün sayfasının adresini yapıştırın. Birden fazla ürün için her satıra bir link yazın.")
    metin = st.text_area(
        "Ürün linkleri", placeholder="https://www.trendyol.com/marka/urun-adi-p-123456789",
    )
    yalniz_bu_satici = st.checkbox("Yalnızca linkteki satıcının yorumlarını al", value=True)
    st.caption(
        "Yalnızca herkese açık, fotoğraflı yorumlar alınır (ürün başına en fazla 30). "
        "Kullanıcı adları alınmaz; istekler arasında en az 2 saniye beklenir."
    )

    if st.button("Yorumları topla", type="primary"):
        urunler, hatalar = toplayici.linkleri_coz(metin)
        if not urunler and not hatalar:
            hatalar.append("Önce bir ürün linki yapıştırın.")
        sonuclar = []
        cubuk = st.progress(0.0, "Başlıyor...")
        for sira, urun in enumerate(urunler, start=1):
            cubuk.progress((sira - 1) / len(urunler), f"{sira}. ürün toplanıyor ({len(urunler)} ürün)...")
            try:
                sonuclar.append(toplayici.urunu_topla(urun, yalniz_bu_satici))
            except toplayici.SiteEngeli as hata:
                hatalar.append(str(hata))
                break  # site izin vermiyorsa ısrar etme
            except toplayici.ToplamaHatasi as hata:
                hatalar.append(f"{urun['urun_id']} numaralı ürün: {hata}")
        cubuk.empty()
        st.session_state["toplama"] = {"sonuclar": sonuclar, "hatalar": hatalar}

    toplama = st.session_state.get("toplama", {"sonuclar": [], "hatalar": []})
    for hata in toplama["hatalar"]:
        st.warning(hata)
    for sonuc in toplama["sonuclar"]:
        st.success(
            f"{sonuc['urun_adi']} ({sonuc['kaynak']}): "
            f"{sonuc['toplanan']} yorum toplandı, {sonuc['yeni']} tanesi yeni."
        )
        st.dataframe(
            sonuc["yorumlar"][["tarih", "puan", "yorum_metni"]],
            column_config={"tarih": "Tarih", "puan": "Puan", "yorum_metni": "Yorum"},
            hide_index=True,
        )

    # Canlı toplama çalışmasa da daha önce toplananlar kullanılabilir.
    onbellek = toplayici.onbellegi_oku()
    if onbellek is not None:
        st.write(f"Önbellekte **{len(onbellek)} yorum** var. Son toplama: {toplayici.son_toplama_zamani()}")
        if st.button("Son toplanan veriyi kullan"):
            veri.kaydet(onbellek)
            st.session_state.pop("rapor", None)
            st.success(f"Toplanan {len(onbellek)} yorum yüklendi.")


def yukleme_raporu():
    """Son yüklemenin sayılarını ve maskelenen yorumları gösterir."""
    rapor = st.session_state.get("rapor")
    if rapor is None:
        return

    st.success(f"{rapor['kaydedilen']} yorum temizlendi ve kaydedildi.")
    kutular = st.columns(3)
    kutular[0].metric("Yüklenen yorum", rapor["okunan"])
    kutular[1].metric("Elenen tekrar", rapor["tekrar"])
    kutular[2].metric("Maskelenen alan", rapor["maskelenen"], help="Yorumların içindeki telefon ve e-postalar")

    if rapor["gecersiz"]:
        st.warning(f"{rapor['gecersiz']} satır atlandı: metni boş, tarihi ya da puanı okunamadı.")
    if rapor["silinen_sutunlar"]:
        st.caption("Kaydedilmeyen sütunlar: " + ", ".join(rapor["silinen_sutunlar"]))


def kayitli_veri():
    """Şu an kayıtlı olan veriyi özetler."""
    tablo = veri.yorumlari_yukle()
    if tablo is None:
        st.info("Henüz veri yok. Demo verisini ya da kendi dosyanızı yükleyin.")
        return

    ilk, son = (gun.split("-") for gun in (tablo["tarih"].min(), tablo["tarih"].max()))
    st.write(
        f"Kayıtlı veri: **{len(tablo)} yorum**, {tablo['urun_adi'].nunique()} ürün, "
        f"{'.'.join(reversed(ilk))} – {'.'.join(reversed(son))}"
    )
    maskeli = tablo[tablo["yorum_metni"].str.contains(r"\[TELEFON\]|\[E-POSTA\]")]
    if not maskeli.empty:
        with st.expander(f"Kişisel verisi maskelenen yorumlar ({len(maskeli)})"):
            for yorum in maskeli.itertuples():
                st.text(f"{yorum.urun_adi}: {yorum.yorum_metni}")


def analiz_bolumu():
    """Kayıtlı yorumları analiz eder; süreyi ve duygu dağılımını gösterir."""
    yorumlar = veri.yorumlari_yukle()
    if yorumlar is None:
        return

    st.header("Analiz")
    st.write("Her yorumun duygusu ve konuları bulunur. Daha önce analiz edilen yorumlar atlanır.")
    if st.button("Analiz et", type="primary"):
        cubuk = st.progress(0.0, "Model hazırlanıyor. İlk çalıştırmada biraz sürebilir...")
        baslangic = time.perf_counter()
        try:
            _, yeni = analiz.analiz_et(
                yorumlar, lambda oran: cubuk.progress(oran, f"Yorumlar okunuyor: %{100 * oran:.0f}")
            )
        except OSError:  # model indirilemedi ya da dosyası eksik
            st.error("Duygu modeli yüklenemedi. İlk çalıştırmada internet bağlantısı gerekir.")
            return
        finally:
            cubuk.empty()
        sure = time.perf_counter() - baslangic
        if yeni:
            st.success(f"{yeni} yorum {sure:.1f} saniyede analiz edildi.".replace(".", ",", 1))
        else:
            st.info("Bütün yorumlar zaten analiz edilmiş; yeniden analiz gerekmedi.")

    sonuc = hesap.verileri_birlestir()  # satıcının düzeltmeleri dahil
    if sonuc is None:
        return
    if len(sonuc) < len(yorumlar):
        st.warning(f"{len(yorumlar) - len(sonuc)} yorum henüz analiz edilmedi.")
    kutular = st.columns(3)
    for kutu, duygu in zip(kutular, ["olumlu", "nötr", "olumsuz"]):
        adet = int((sonuc["duygu"] == duygu).sum())
        kutu.metric(duygu.capitalize(), f"{adet} yorum", f"%{100 * adet / len(sonuc):.0f}",
                    delta_color="off", delta_arrow="off")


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
    st.header("Veri yükleme")
    st.caption(
        "Yüklediğiniz veri öncekinin yerine geçer. Kullanıcı adları kaydedilmez; "
        "yorumların içindeki telefon ve e-postalar maskelenir."
    )
    dosya_sekmesi, link_sekmesi = st.tabs(["Dosyadan yükle", "Linkten topla"])
    with dosya_sekmesi:
        sol, sag = st.columns(2)
        with sol:
            demo_yukleme()
        with sag:
            dosya_yukleme()
        yukleme_raporu()
    with link_sekmesi:
        linkten_toplama()

    st.divider()
    kayitli_veri()
    analiz_bolumu()


# Soldaki menü. Dosya adlarında Türkçe harf kullanmıyoruz (Windows'ta sorun
# çıkarabilir); ekranda görünecek adları burada veriyoruz. Klasörün adı "pages" değil,
# çünkü Streamlit o adı görünce bu menü yerine dosya adlarını listeleyebiliyor.
st.logo("gorsel/logo.svg", size="large")
ana_sayfa_kaydi = st.Page(ana_sayfa, title="Ana Sayfa", default=True)
menu = st.navigation([
    ana_sayfa_kaydi,
    st.Page("sayfalar/1_Pano.py", title="Pano"),
    st.Page("sayfalar/2_Urun_Detayi.py", title="Ürün Detayı"),
    st.Page("sayfalar/3_Haftalik_Ozet.py", title="Haftalık Özet"),
    st.Page("sayfalar/4_Olcum.py", title="Ölçüm"),
])
kenar_cubugu()
veri_notu()
menu.run()
