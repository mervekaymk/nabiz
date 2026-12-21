"""Toplayıcı, internete bağlanmadan uydurma bir sayfayla denenir.

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m testler.test_toplayici
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from nabiz import toplayici as t

# 1. Linkler
urunler, hatalar = t.linkleri_coz(
    "https://www.trendyol.com/marka/urun-p-123?boutiqueId=61&merchantId=45\n"
    "trendyol.com/marka/urun-p-123?merchantId=45\n"  # aynı ürün, bir kez sayılmalı
    "https://www.trendyol.com/magaza/ornek-m-45\n"
    "https://trendyol.com.ornek.com/marka/urun-p-9\n"
)
assert [u["adres"] for u in urunler] == ["https://www.trendyol.com/marka/urun-p-123/yorumlar?merchantId=45"]
assert len(hatalar) == 2
print("Linkler doğru ayrıştı.")


# 2. Sayfa okuma: kullanıcı adı alınmaz, diğer satıcı ve tekrarlar ayıklanır
def yorum(no, metin, satici="Bizim Mağaza"):
    return {"reviewId": no, "comment": metin, "rate": 4, "sellerName": satici,
            "userFullName": "Gizli Kişi", "lastModifiedDate": 1766491200000}


def sayfa(*yorumlar):
    icerik = {"product": {"id": 123, "name": "Şal", "brand": {"name": "Örnek"}, "category": {"name": "Aksesuar"},
                          "merchantListing": {"merchant": {"name": "Bizim Mağaza"}}},
              "reviewImages": {"content": list(yorumlar)}}
    return "<script>" + t.VERI_BASI + json.dumps(icerik) + "</script>"


ilk = sayfa(yorum(1, "Çok güzel"), yorum(1, "Çok güzel"), yorum(2, "Ara beni 0500 000 00 12"),
            yorum(3, "Başka satıcı", "Diğer Mağaza"))
ham, bilgi = t.yorumlari_ayikla(ilk)
assert len(ham) == 2 and "Gizli" not in ham.to_csv()
assert len(t.yorumlari_ayikla(ilk, yalniz_bu_satici=False)[0]) == 3
print("Sayfa doğru okundu, kullanıcı adı alınmadı.")

# 3. Önbellek: ikinci toplamada yalnızca yeni yorum eklenir
with tempfile.TemporaryDirectory() as klasor:
    t.ONBELLEK, t.SON_TOPLAMA = Path(klasor), Path(klasor) / "son_toplama.json"
    with patch.object(t, "sayfa_getir", return_value=ilk):
        assert t.urunu_topla(urunler[0])["yeni"] == 2
        assert t.urunu_topla(urunler[0])["yeni"] == 0
    with patch.object(t, "sayfa_getir", return_value=sayfa(yorum(1, "Çok güzel"), yorum(4, "Yeni yorum"))):
        assert t.urunu_topla(urunler[0])["yeni"] == 1
    onbellek = t.onbellegi_oku()
    assert len(onbellek) == 3 and onbellek["yorum_metni"].str.contains(r"\[TELEFON\]").sum() == 1
print("Önbelleğe yalnızca yeni yorumlar eklendi.")

# 4. Hatalar anlaşılır mesaja dönüşür
t.BEKLEME = 0
for yanit, beklenen in [(Mock(status_code=403), "izin vermiyor"), (Mock(status_code=404), "bulunamadı"),
                        (requests.Timeout(), "zamanında"), (requests.ConnectionError(), "bağlanılamadı")]:
    ayar = {"side_effect": yanit} if isinstance(yanit, Exception) else {"return_value": yanit}
    with patch.object(t.requests, "get", **ayar):
        try:
            t.sayfa_getir("https://www.trendyol.com/x")
            raise AssertionError("hata bekleniyordu")
        except t.ToplamaHatasi as hata:
            assert beklenen in str(hata)
try:
    t.yorumlari_ayikla("<html>bambaşka bir sayfa</html>")
    raise AssertionError("hata bekleniyordu")
except t.ToplamaHatasi as hata:
    assert "yapısı değişmiş" in str(hata)
print("Hatalar anlaşılır mesaja dönüştü.\n\nToplayıcı testi geçti.")
