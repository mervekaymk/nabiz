"""Kişisel veri gerçekten temizleniyor mu?

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m testler.test_maskeleme
"""

import io

from nabiz.veri import (DEMO_DOSYASI, dosya_oku, kisisel_veriyi_maskele, sutunlari_tahmin_et,
                        tarihi_coz, yorumlari_temizle)

# 1. Maskelenmesi gerekenler
for girdi, beklenen in [
    ("Beni arayın: 0500 000 00 12", "Beni arayın: [TELEFON]"),
    ("numaram +90 500 000 00 34", "numaram [TELEFON]"),
    ("05000000056 numaradan", "[TELEFON] numaradan"),
    ("(0500) 000 00 78 yazın", "[TELEFON] yazın"),
    ("500-000-00-90", "[TELEFON]"),
    ("0 500 00 00 011", "[TELEFON]"),
    ("ayse.ornek@example.com adresine", "[E-POSTA] adresine"),
    ("0500 000 00 12 ya da ali@ornek.com.tr", "[TELEFON] ya da [E-POSTA]"),
]:
    sonuc, _ = kisisel_veriyi_maskele(girdi)
    print(f"{girdi:<42} -> {sonuc}")
    assert sonuc == beklenen, f"beklenen: {beklenen}"

# 2. Dokunulmaması gerekenler
for girdi in ["38 giyerim, 40 aldım", "36 38 40 42 44 bedenleri var", "24.12.2026 günü geldi",
              "3 ayda 15000 TL harcadım", "10/10 ürün, 2 tane aldım"]:
    assert kisisel_veriyi_maskele(girdi) == (girdi, 0), girdi

# 3. Tarih biçimleri
for girdi in ["2026-12-24", "24.12.2026", "24/12/2026", "24 Aralık 2026", "2026-12-24 00:00:00"]:
    assert tarihi_coz(girdi) == "2026-12-24", girdi
assert tarihi_coz("dün") is None

# 4. Demo dosyası baştan sona
with open(DEMO_DOSYASI, "rb") as dosya:
    ham = dosya_oku(dosya, DEMO_DOSYASI.name)
temiz, rapor = yorumlari_temizle(ham, sutunlari_tahmin_et(ham.columns))
print("\nDemo verisi:", rapor)
assert (rapor["okunan"], rapor["tekrar"], rapor["maskelenen"], rapor["gecersiz"]) == (703, 6, 5, 0)
assert "kullanici_adi" not in temiz.columns
assert not temiz["yorum_metni"].str.contains(r"@|\d{7}").any()

# 5. Türkçe Excel'den çıkan, sütun adları farklı, bozuk satırlı bir dosya
ornek = ("Müşteri;Ürün;Yorum Tarihi;Yıldız;Yorum\n"
         "Ayşe Örnek;Şal;24 Aralık 2026;5;Çok güzel, İnce ve şık\n"
         "Ali Örnek;Şal;tarih yok;4;Tarihi bozuk\n"
         "Can Örnek;Şal;25.12.2026;9;Puanı bozuk\n"
         "Can Örnek;Bere;25.12.2026;2;Soldu, 0500 000 00 77 arayın\n"
         "Can Örnek;Bere;25.12.2026;2;Soldu, 0500 000 00 77 arayın\n")
ham = dosya_oku(io.BytesIO(ornek.encode("cp1254")), "ornek.csv")
temiz, rapor = yorumlari_temizle(ham, sutunlari_tahmin_et(ham.columns))
print("Örnek dosya:", rapor)
assert rapor["kaydedilen"] == 2 and rapor["gecersiz"] == 2
assert rapor["tekrar"] == 1 and rapor["maskelenen"] == 1  # elenen tekrar sayılmaz
assert "Örnek" not in temiz.to_csv()

print("\nMaskeleme testi geçti.")
