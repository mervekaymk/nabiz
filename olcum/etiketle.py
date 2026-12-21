"""Konu ölçümü için elle işaretlenecek 100 yorumluk Excel dosyasını hazırlar.

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m olcum.etiketle
Yorumlar eğitimde kullanılmayan test.csv'den seçilir. Programın bulduğu konular dosyaya
yazılmaz: işaretleyen kişi onları görürse etkilenir ve ölçüm olduğundan iyi çıkar.
Kelime listesi geliştirilince komut yeniden çalıştırılır; daha önce kullanılmamış yorumlarla
yeni bir dosya (2. tur) oluşur. Böylece liste, görmediği yorumlarla ölçülür.
"""

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from nabiz import hesap, veri
from nabiz.veri import kucuk_harf

KLASOR = Path(__file__).resolve().parent
HICBIRI = "hiçbiri"
BASLIK_SATIRI = 3
EN_UZUN = 300  # uzun yorumları işaretlemek zor
TOHUM = 42

# Yorumlar iki gruptan rastgele seçilir. Konu sözlüğündeki kelimelere göre seçmiyoruz;
# öyle yapsaydık sözlüğün kaçırdığı yorumlar ölçüme hiç girmezdi.
GIYIM_URUNU = (r"\b(?:elbise|gömle|pantolon|tişört|nevresim|tayt|kazak|hırka|ceket|etek|eteğ|bluz|sweat"
               r"|eşofman|pijama|çorap|sütyen|atlet|şort|yelek|yeleğ|kaban|çarşaf|battaniye|tunik|jean|mayo|bikini)")
SIPARIS_SURECI = r"\b(?:sipariş|satıcı|mağaza|iade|elime|ulaş|hasar|gönder|iletişim|mesaj)"
GRUPLAR = [(GIYIM_URUNU, 60), (SIPARIS_SURECI, 40)]

ACIKLAMALAR = {
    "beden-kalıp": "Ürünün ölçüsü ve üstte duruşu: dar, bol, kısa, uzun, tam oldu.",
    "kumaş-kalite": "Malzeme, dikiş, sağlamlık, genel kalite: ince, tüylendi, kaliteli.",
    "renk-görünüm": "Renk, desen, şıklık, fotoğrafa benzeyip benzemediği.",
    "paketleme": "Kutunun, poşetin durumu; ürünün kırık, ezik ya da dökülmüş gelmesi.",
    "kargo-teslimat": "Ne kadar sürede geldiği, kargo firması, kurye.",
    "fiyat-değer": "Fiyat, indirim, parasını hak edip etmediği.",
    "satıcı iletişimi": "Satıcının cevabı, ilgisi, yanlış ya da eksik ürün gönderince tutumu.",
    HICBIRI: "Yedi konunun hiçbiri geçmiyor. Örnek: \"Çok beğendim, tavsiye ederim.\"",
}


def etiket_dosyasi(tur):
    return KLASOR / ("konu_etiketleme.xlsx" if tur == 1 else f"konu_etiketleme_{tur}.xlsx")


def son_tur():
    """Var olan son işaretleme dosyasının tur numarası; hiç yoksa 0."""
    tur = 0
    while etiket_dosyasi(tur + 1).exists():
        tur += 1
    return tur


def yorumlari_sec(tur=1):
    """Her gruptan istenen sayıda yorum seçer, maskeler ve karıştırır. Önceki turdaki yorumları almaz."""
    kullanilan = {metin for onceki in range(1, tur)
                  for metin in pd.read_excel(etiket_dosyasi(onceki), header=BASLIK_SATIRI - 1, dtype=str)["Yorum"]}
    test = pd.read_csv(KLASOR / "test.csv", usecols=["metin"]).astype(str).drop_duplicates()
    test = test[test["metin"].str.len() <= EN_UZUN]
    test["metin"] = [veri.kisisel_veriyi_maskele(metin)[0] for metin in test["metin"]]
    test = test[~test["metin"].isin(kullanilan)]
    kucuk = test["metin"].map(kucuk_harf)
    secilen = pd.Index([])
    for desen, adet in GRUPLAR:
        adaylar = test[kucuk.str.contains(desen)].drop(secilen, errors="ignore")
        secilen = secilen.append(adaylar.sample(adet, random_state=TOHUM).index)
    return test.loc[secilen, "metin"].sample(frac=1, random_state=TOHUM).tolist()


def excel_yaz(metinler, dosya):
    """İşaretleme sayfasını ve açıklama sayfasını yazar."""
    kitap = Workbook()
    sayfa = kitap.active
    sayfa.title = "İşaretle"
    sutunlar = [*hesap.KONULAR, HICBIRI]
    son_harf = get_column_letter(2 + len(sutunlar))
    ilk, son = BASLIK_SATIRI + 1, BASLIK_SATIRI + len(metinler)
    lacivert, cizgi = PatternFill("solid", fgColor="1F3A6E"), Side(style="thin", color="D5DAE3")

    sayfa["A1"] = "Yorumda geçen her konunun altına x yaz. Hiçbiri geçmiyorsa son sütuna x yaz."
    sayfa["A1"].font = Font(bold=True, size=13)
    dolu_mu = "+".join(f'({harf}{ilk}:{harf}{son}<>"")' for harf in map(get_column_letter, range(3, 3 + len(sutunlar))))
    sayfa["A2"] = f'="İşaretlenen yorum: "&SUMPRODUCT(--(({dolu_mu})>0))&" / {len(metinler)}"'
    sayfa.append(["No", "Yorum", *sutunlar])
    for no, metin in enumerate(metinler, start=1):
        sayfa.append([no, metin])
        sayfa.cell(BASLIK_SATIRI + no, 2).data_type = "s"  # "=" ile başlayan yorum formül sanılmasın
        satir_sayisi = max(1, -(-len(metin) // 62))
        sayfa.row_dimensions[BASLIK_SATIRI + no].height = max(24, 16 * satir_sayisi + 6)

    for satir in sayfa.iter_rows(min_row=BASLIK_SATIRI, max_row=son, max_col=2 + len(sutunlar)):
        for hucre in satir:
            hucre.border = Border(bottom=cizgi, right=cizgi)
            hucre.alignment = Alignment(vertical="center", wrap_text=True,
                                        horizontal="left" if hucre.column == 2 else "center")
            if hucre.row == BASLIK_SATIRI:
                hucre.fill, hucre.font = lacivert, Font(bold=True, color="FFFFFF")
    sayfa.row_dimensions[BASLIK_SATIRI].height = 34
    sayfa.column_dimensions["A"].width, sayfa.column_dimensions["B"].width = 6, 70
    for no in range(3, 3 + len(sutunlar)):
        sayfa.column_dimensions[get_column_letter(no)].width = 12
    sayfa.freeze_panes = f"C{ilk}"

    alan = f"C{ilk}:{son_harf}{son}"
    liste = DataValidation(type="list", formula1='"x"', allow_blank=True, showErrorMessage=True,
                           errorTitle="Yalnızca x", error="Konu geçiyorsa x yaz, geçmiyorsa boş bırak.")
    sayfa.add_data_validation(liste)
    liste.add(alan)
    # Hem konu hem "hiçbiri" işaretliyse kırmızı; işaretlenen satır yeşil
    son_konu = get_column_letter(1 + len(sutunlar))
    sayfa.conditional_formatting.add(f"A{ilk}:{son_harf}{son}", FormulaRule(
        formula=[f'AND(${son_harf}{ilk}<>"",COUNTA($C{ilk}:${son_konu}{ilk})>0)'],
        fill=PatternFill("solid", bgColor="F8C9CA"), stopIfTrue=True))
    sayfa.conditional_formatting.add(f"A{ilk}:{son_harf}{son}", FormulaRule(
        formula=[f"COUNTA($C{ilk}:${son_harf}{ilk})>0"], fill=PatternFill("solid", bgColor="E3F4EA")))

    yardim = kitap.create_sheet("Konular ne demek")
    kurallar = ["Konu övülse de eleştirilse de işaretle: \"kumaşı güzel\" de \"kumaşı kötü\" de kumaş-kalite.",
                "Bir yorumda birden fazla konu olabilir; hepsini işaretle.",
                "Kararsız kalırsan yorumda açıkça yazana bak, tahmin yürütme.",
                "Yarım bırakabilirsin: yalnızca işaretlediğin yorumlar ölçülür."]
    for satir in [["Konu", "Ne zaman işaretlenir?"], *ACIKLAMALAR.items(), [], *[["Kural", k] for k in kurallar]]:
        yardim.append(list(satir))
    for hucre in yardim[1]:
        hucre.fill, hucre.font = lacivert, Font(bold=True, color="FFFFFF")
    for satir in yardim.iter_rows(min_row=2):
        satir[0].font = Font(bold=True)
        satir[-1].alignment = Alignment(wrap_text=True, vertical="center")
    yardim.column_dimensions["A"].width, yardim.column_dimensions["B"].width = 20, 95
    kitap.save(dosya)


def etiketleri_oku(dosya):
    """İşaretlenen yorumları (metin, konu kümesi) olarak döndürür; "hiçbiri" boş kümedir."""
    tablo = pd.read_excel(dosya, header=BASLIK_SATIRI - 1, dtype=str, keep_default_na=False)
    etiketler = []
    for _, satir in tablo.iterrows():
        konular = {konu for konu in hesap.KONULAR if satir[konu].strip()}
        hicbiri = bool(satir[HICBIRI].strip())
        if konular and hicbiri:
            raise ValueError(f"{satir['No']}. yorumda hem konu hem \"{HICBIRI}\" işaretli; birini sil.")
        if konular or hicbiri:
            etiketler.append((satir["Yorum"], konular))
    return etiketler


if __name__ == "__main__":
    tur = son_tur()
    if tur and not etiketleri_oku(etiket_dosyasi(tur)):  # önce eldeki dosya işaretlensin
        print(f"{etiket_dosyasi(tur).name} henüz işaretlenmemiş; yeni dosya oluşturulmadı.")
    else:
        excel_yaz(yorumlari_sec(tur + 1), etiket_dosyasi(tur + 1))
        print(f"Hazır: {etiket_dosyasi(tur + 1)}")
