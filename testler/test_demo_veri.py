"""Demo verisi, planlanan hikâyeyi gerçekten taşıyor mu?

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m testler.test_demo_veri
"""

from nabiz.demo_veri import demo_verisi_uret

# Aynen kopyalanan yorumlar sayıları bozmasın diye önce tekrarları çıkarıyoruz.
veri = demo_verisi_uret().drop_duplicates(["urun_adi", "tarih", "yorum_metni"])


def say(urun, baslangic, bitis, *konular):
    """(şikâyet sayısı, toplam yorum) döndürür."""
    donem = veri[(veri["urun_adi"] == urun) & veri["tarih"].between(baslangic, bitis)]
    return int(donem["sikayet"].isin(konular).sum()), len(donem)


def goster(baslik, sonuc):
    print(f"{baslik:<48} {sonuc[0]:>3} / {sonuc[1]:<3} = %{100 * sonuc[0] / sonuc[1]:.0f}")
    return sonuc[0] / sonuc[1]


saten, nevresim = "Saten Elbise Siyah", "Pamuk Nevresim Takımı"
keten, tayt = "Keten Gömlek Beyaz", "Yüksek Bel Spor Tayt"

once = goster("Saten, beden: önceki ay", say(saten, "2026-11-14", "2026-12-13", "beden"))
sonra = goster("Saten, beden: son 14 gün", say(saten, "2026-12-14", "2026-12-27", "beden"))
assert round(once, 2) == 0.06 and round(sonra, 2) == 0.29

once = goster("Nevresim, paket+kargo: önceki haftalar", say(nevresim, "2026-11-02", "2026-12-20", "paket", "kargo"))
sonra = goster("Nevresim, paket+kargo: son 7 gün", say(nevresim, "2026-12-21", "2026-12-27", "paket", "kargo"))
assert sonra > 2 * once

goster("Keten, renk: ilk 2 gün", say(keten, "2026-12-23", "2026-12-24", "renk"))
goster("Keten, renk: 27 Aralık'a kadar", say(keten, "2026-12-23", "2026-12-27", "renk"))
assert say(keten, "2026-12-23", "2026-12-24", "renk")[0] == 4
assert say(keten, "2026-12-23", "2026-12-27", "renk")[0] >= 5

once = goster("Tayt, beden: Kasım", say(tayt, "2026-11-02", "2026-11-30", "beden"))
sonra = goster("Tayt, beden: 1 Aralık sonrası", say(tayt, "2026-12-01", "2026-12-27", "beden"))
assert sonra < once / 3

# Uyarı kuralı (son 7 gün > 2 x önceki 30 gün) hangi ürün ve konularda çalışıyor?
print("\nUyarı kuralına uyanlar (gerçek etiketlerle):")
uyanlar = []
for urun in veri["urun_adi"].unique():
    for konu in ("beden", "kumas", "renk", "paket", "kargo", "fiyat", "satici"):
        yeni, yeni_toplam = say(urun, "2026-12-21", "2026-12-27", konu)
        eski, eski_toplam = say(urun, "2026-11-21", "2026-12-20", konu)
        eski_oran = eski / eski_toplam if eski_toplam else 0
        if yeni >= 5 and yeni / yeni_toplam > 2 * eski_oran:
            uyanlar.append((urun, konu))
            print(f"  {urun} x {konu}: %{100 * eski_oran:.0f} -> %{100 * yeni / yeni_toplam:.0f}")
assert set(uyanlar) == {(saten, "beden"), (nevresim, "paket"), (keten, "renk")}

print("\nHikâye doğrulandı.")
