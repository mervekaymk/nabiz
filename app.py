"""Nabız - başlangıç dosyası ve ana sayfa.

Uygulama buradan başlar: streamlit run app.py
Dosyanın sonundaki menü, sayfalar/ klasöründeki sayfaları Türkçe adlarıyla listeler.
"""

import time

import pandas as pd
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


# ---------- Veriyi açma: hangi yoldan gelirse gelsin kaydet + analiz et ----------

def ac_ve_analiz_et(tablo):
    """Yorumları kaydeder ve hemen analiz eder; kullanıcı ayrıca bir düğmeye basmaz. Başarılıysa True."""
    cubuk = st.progress(0.0, "Yorumlar okunuyor. İlk seferde biraz sürebilir...")
    baslangic = time.perf_counter()
    try:
        _, yeni = analiz.analiz_et(
            tablo, lambda oran: cubuk.progress(oran, f"Yorumlar okunuyor: %{100 * oran:.0f}")
        )
    except OSError:  # model indirilemedi ya da dosyası eksik
        st.error("Duygu modeli yüklenemedi. İlk çalıştırmada internet bağlantısı gerekir.")
        return False
    finally:
        cubuk.empty()
    veri.kaydet(tablo)  # analiz bittikten sonra: yarım kalan veri ekranlara düşmesin
    sure = f"{time.perf_counter() - baslangic:.1f}".replace(".", ",")
    st.session_state["mesaj"] = f"{len(tablo)} yorum hazır." + (f" Analiz {sure} saniye sürdü." if yeni else "")
    st.session_state.pop("rapor", None)
    st.session_state.pop("eksikler", None)
    return True


def dosyayi_ac(ham, eslestirme):
    """Ham dosyayı temizler, analiz eder ve temizlik raporunu ekranda göstermek için saklar."""
    temiz, rapor = veri.yorumlari_temizle(ham, eslestirme)
    if temiz.empty:
        st.error("Bu dosyada kullanılabilir yorum bulunamadı. Tarih ve puan sütunlarını kontrol edin.")
        return False
    if not ac_ve_analiz_et(temiz):
        return False
    st.session_state["rapor"] = rapor
    return True


def ornek_magazayi_ac():
    """Örnek mağazayı ilk hâliyle açar: düzeltmeler silinir, "Yapıldı" kaydı başa döner."""
    with open(veri.DEMO_DOSYASI, "rb") as dosya:
        ham = veri.dosya_oku(dosya, veri.DEMO_DOSYASI.name)
    if dosyayi_ac(ham, veri.sutunlari_tahmin_et(ham.columns)):
        geri_bildirim.DOSYA.unlink(missing_ok=True)
        aksiyon.demo_kaydini_yukle()
        st.switch_page(ana_sayfa_kaydi)


@st.dialog("Örnek mağazaya dön")
def donme_penceresi():
    """Silinecek bir işaretleme varsa önce onay ister."""
    st.write("Yaptığınız düzeltmeler ve \"Yapıldı\" işaretleri silinir. Bu işlem geri alınamaz.")
    if st.button("Sil ve örnek mağazaya dön", type="primary"):
        ornek_magazayi_ac()


def ornek_magaza_dugmesi(yer, yazi, **ayar):
    """Örnek mağazayı açan düğme; kaybolacak bir şey yoksa soru sormaz."""
    if yer.button(yazi, **ayar):
        if len(geri_bildirim.oku()) or aksiyon.oku() not in ([], [aksiyon.DEMO_KAYDI]):
            donme_penceresi()
        else:
            ornek_magazayi_ac()


def acik_veri():
    """Her sayfanın üstünde şu an hangi yorumlara bakıldığını yazar."""
    tablo = veri.yorumlari_yukle()
    if tablo is None:
        return
    urunler = tablo["urun_adi"].unique()
    if veri.demo_mu(tablo):
        st.info(f"Şu an açık: **Örnek mağaza** ({len(urunler)} ürün, {len(tablo)} yorum). "
                "Veriler temsilîdir; gerçek ürün ya da kişilere ait değildir.")
    else:
        ad = urunler[0] if len(urunler) == 1 else f"{len(urunler)} ürün"
        st.info(f"Şu an açık: **{ad}** ({len(tablo)} yorum)")
        ornek_magaza_dugmesi(st.sidebar, "Örnek mağazaya dön")


# ---------- Ana sayfadaki üç yol ----------

def link_sekmesi_icerigi():
    """Trendyol ürün linkinden yorum toplar ve sonucu hemen açar."""
    metin = st.text_area("Trendyol ürün linki", height=80,
                         placeholder="https://www.trendyol.com/marka/urun-adi-p-123456789",
                         help="Birden fazla ürün için her satıra bir link yazın.")
    yalniz_bu_satici = st.checkbox("Yalnızca linkteki satıcının yorumlarını al", value=True,
                                   help="Kapatırsanız aynı ürünü satan bütün satıcıların yorumları gelir.")
    if st.button("Yorumları getir ve analiz et", type="primary"):
        st.session_state.pop("eksikler", None)
        linkleri_topla(metin, yalniz_bu_satici)
    st.caption("Ürün başına en fazla 30 fotoğraflı yorum alınır. Kullanıcı adları alınmaz.")

    # Canlı toplama olmadıysa aynı ürünün daha önce toplanan yorumları açılabilir
    eksikler = st.session_state.get("eksikler", [])
    if eksikler and st.button("Bu ürünün daha önce toplanan yorumlarını aç"):
        if ac_ve_analiz_et(pd.concat(eksikler).drop_duplicates("yorum_id")):
            st.rerun()


def linkleri_topla(metin, yalniz_bu_satici):
    """Linklerdeki ürünleri sırayla toplar; yalnızca bu ürünleri açar."""
    urunler, hatalar = toplayici.linkleri_coz(metin)
    if not urunler and not hatalar:
        hatalar.append("Önce bir ürün linki yapıştırın.")
    toplananlar, eksikler = [], []
    cubuk = st.progress(0.0, "Başlıyor...")
    for sira, urun in enumerate(urunler):
        cubuk.progress(sira / len(urunler), f"{sira + 1}. ürün toplanıyor ({len(urunler)} ürün)...")
        try:
            toplananlar.append(toplayici.urunu_topla(urun, yalniz_bu_satici)["yorumlar"])
        except toplayici.ToplamaHatasi as hata:
            hatalar.append(f"{urun['urun_id']} numaralı ürün: {hata}")
            eski = toplayici.onbellegi_oku(f"{urun['urun_id']}-*")
            if eski is not None:
                eksikler.append(eski)
            if isinstance(hata, toplayici.SiteEngeli):
                break  # site izin vermiyorsa ısrar etme
    cubuk.empty()

    if toplananlar and ac_ve_analiz_et(pd.concat(toplananlar).drop_duplicates("yorum_id")):
        st.session_state["uyarilar"] = hatalar  # toplanamayan ürün varsa yenilenen sayfada da görünsün
        st.rerun()
    for hata in hatalar:
        st.warning(hata)
    st.session_state["eksikler"] = eksikler


def dosya_sekmesi_icerigi():
    """Kullanıcının dosyasını alır, sütunlarını eşleştirir ve açar."""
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
    elif st.button("Dosyayı aç ve analiz et", type="primary"):
        if dosyayi_ac(ham, eslestirme):
            st.rerun()


# ---------- Sonuç ----------

def temizlik_raporu():
    """Dosyadan kaç yorum okundu, kaç tekrar elendi, kaç kişisel bilgi gizlendi?"""
    rapor = st.session_state.get("rapor")
    if rapor is not None:
        yazi = (f"Okunan {rapor['okunan']} yorum · elenen tekrar {rapor['tekrar']} · "
                f"gizlenen telefon ve e-posta {rapor['maskelenen']}")
        if rapor["silinen_sutunlar"]:
            yazi += " · kaydedilmeyen sütunlar: " + ", ".join(rapor["silinen_sutunlar"])
        st.caption(yazi)
        if rapor["gecersiz"]:
            st.warning(f"{rapor['gecersiz']} satır atlandı: metni boş, tarihi ya da puanı okunamadı.")

    tablo = veri.yorumlari_yukle()
    maskeli = tablo[tablo["yorum_metni"].str.contains(r"\[TELEFON\]|\[E-POSTA\]")]
    if not maskeli.empty:
        with st.expander(f"Kişisel verisi gizlenen yorumlar ({len(maskeli)})"):
            for yorum in maskeli.itertuples():
                st.text(f"{yorum.urun_adi}: {yorum.yorum_metni}")


def sonuc_ozeti():
    """Açık olan yorumların kısa sonucu ve ayrıntıya götüren tek düğme."""
    sonuc = hesap.verileri_birlestir()  # satıcının düzeltmeleri dahil
    if sonuc is None:
        return
    st.divider()
    st.header("Sonuç")
    if "mesaj" in st.session_state:
        st.success(st.session_state.pop("mesaj"))
    for uyari_yazisi in st.session_state.pop("uyarilar", []):
        st.warning(uyari_yazisi)

    kutular = st.columns(3)
    for kutu, duygu in zip(kutular, ["olumlu", "nötr", "olumsuz"]):
        adet = int((sonuc["duygu"] == duygu).sum())
        kutu.metric(duygu.capitalize(), f"{adet} yorum", f"%{100 * adet / len(sonuc):.0f}",
                    delta_color="off", delta_arrow="off")
    # Tek üründe pano boş kalır; doğrudan o ürünün yorumlarına götür
    tek_urun = sonuc["urun_adi"].nunique() == 1
    if st.button("Bu ürünün ayrıntısını gör" if tek_urun else "Panoyu aç", type="primary",
                 icon=":material/arrow_forward:"):
        st.switch_page("sayfalar/2_Urun_Detayi.py" if tek_urun else "sayfalar/1_Pano.py")
    temizlik_raporu()


def ana_sayfa():
    """Nabız'ı tanıtır; yorumların nereden geleceğini sorar, sonucu gösterir."""
    st.title("Nabız")
    st.subheader("Müşteri yorumlarını haftalık yapılacaklar listesine çevirir")
    st.write("Hangi yorumlara bakalım? Birini seçin; Nabız yorumları okuyup sonucu aşağıda gösterir.")
    link, ornek, dosya = st.tabs(["Ürün linki", "Örnek mağaza", "Kendi dosyam"])
    with link:
        link_sekmesi_icerigi()
    with ornek:
        st.write("8 ürünlü temsilî bir mağaza. Uyarılar ve haftalık özet en iyi burada görünür.")
        ornek_magaza_dugmesi(st, "Örnek mağazayı aç", type="primary")
    with dosya:
        dosya_sekmesi_icerigi()
    sonuc_ozeti()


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
acik_veri()
menu.run()
