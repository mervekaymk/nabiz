"""Konu bulma ve yorumu parçalara bölme testi (duygu modeli gerekmez).

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m testler.test_analiz
"""

from nabiz.analiz import konu_bul, konu_desenleri, parcalara_bol

assert len(konu_desenleri()) == 7

# 1. Yorum -> beklenen konular
for yorum, beklenen in [
    ("KALIBI DAR, bir beden büyük alın", {"beden-kalıp"}),
    ("Kumaşı güzel ama kargo çok geç geldi", {"kumaş-kalite", "kargo-teslimat"}),
    ("kumasi cok ince, fiyati uygun", {"kumaş-kalite", "fiyat-değer"}),  # Türkçe harfsiz yazım
    ("Paket ezik geldi, satıcı cevap vermedi", {"paketleme", "satıcı iletişimi"}),
    ("RENGİ FOTOĞRAFTAKİNDEN FARKLI", {"renk-görünüm"}),  # büyük İ harfi
    ("O kadar rahat ki", set()),  # "kadar" içindeki "dar" sayılmaz
    ("Dikkatimi çekti, aldım", set()),
]:
    assert set(konu_bul(yorum)) == beklenen, (yorum, konu_bul(yorum))

# 2. Eşleşen kelime, yorumda yazıldığı biçimiyle saklanır
assert konu_bul("KALIBI dar")["beden-kalıp"] == ["KALIBI", "dar"]

# 3. Karışık yorum doğru yerden bölünür
assert parcalara_bol("Kumaşı güzel ama kargo geç geldi. İade ettim!") == [
    "Kumaşı güzel", "ama kargo geç geldi", "İade ettim!"]
assert parcalara_bol("2.5 kg verdim") == ["2.5 kg verdim"]

print("Analiz testi geçti.")
