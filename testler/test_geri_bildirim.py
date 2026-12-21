"""Düzeltmelerin kaydedilip model sonucunun yerine geçtiğini doğrular (geçici dosyayla).

Çalıştırma (proje klasöründe):  .venv\\Scripts\\python -m testler.test_geri_bildirim
"""

import tempfile
from pathlib import Path

import pandas as pd

from nabiz import geri_bildirim as gb

model = pd.DataFrame([["Y1", "olumsuz", "kumaş-kalite", "kumaş-kalite"], ["Y2", "olumlu", "diğer", ""]],
                     columns=["yorum_id", "duygu", "konular", "olumsuz_konular"])


def satir(no):
    return gb.uygula(model).iloc[no][["duygu", "konular", "olumsuz_konular", "duzeltildi"]].tolist()


with tempfile.TemporaryDirectory() as klasor:
    gb.DOSYA = Path(klasor) / "geri_bildirim.csv"  # gerçek kayda dokunma

    assert satir(0) == ["olumsuz", "kumaş-kalite", "kumaş-kalite", False]

    # Düzeltme modelin yerine geçer, diğer yorum değişmez
    gb.kaydet("Y1", "Kumaşı çok güzel", "olumlu", ["kumaş-kalite"], [])
    assert satir(0) == ["olumlu", "kumaş-kalite", "", True]
    assert satir(1) == ["olumlu", "diğer", "", False]

    # Aynı yorum yeniden düzeltilirse tek kayıt kalır; şikâyet konusu, konulara da eklenir
    gb.kaydet("Y1", "Kumaşı çok güzel", "olumsuz", ["kumaş-kalite"], ["paketleme"])
    assert len(gb.oku()) == 1
    assert satir(0) == ["olumsuz", "kumaş-kalite|paketleme", "paketleme", True]

    # Konu seçilmezse "diğer" yazılır
    gb.kaydet("Y2", "Beğenmedim", "olumsuz", [], [])
    assert satir(1) == ["olumsuz", "diğer", "diğer", True]

    gb.geri_al("Y1")
    assert satir(0) == ["olumsuz", "kumaş-kalite", "kumaş-kalite", False]

print("Geri bildirim testi geçti.")
