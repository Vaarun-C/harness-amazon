from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from harness import chinese

FONT = Path("/System/Library/Fonts/STHeiti Medium.ttc")


@pytest.mark.skipif(not FONT.exists(), reason="needs a Chinese font")
def test_finds_only_chinese_text(tmp_path):
    img = Image.new("RGB", (600, 300), "white")
    d = ImageDraw.Draw(img)
    d.text((40, 60), "宠物碗 防滑", font=ImageFont.truetype(str(FONT), 48), fill="black")
    d.text((40, 180), "Pet bowl 500ml", font=ImageFont.truetype(str(FONT), 40), fill="black")
    img.save(tmp_path / "a.jpg")
    found = chinese.find(tmp_path / "a.jpg")
    assert [f["text"] for f in found] == ["宠物碗防滑"]
    x0, y0, x1, y1 = found[0]["box"]
    assert 0 < x0 < x1 < 0.6 and 0.1 < y0 < y1 < 0.45


def test_blank_image_has_none(tmp_path):
    Image.new("RGB", (200, 200), "white").save(tmp_path / "b.jpg")
    assert chinese.find(tmp_path / "b.jpg") == []


@pytest.mark.skipif(not FONT.exists(), reason="needs a Chinese font")
def test_read_returns_all_text_with_han_flag(tmp_path):
    img = Image.new("RGB", (600, 300), "white")
    d = ImageDraw.Draw(img)
    d.text((40, 60), "宠物碗 防滑", font=ImageFont.truetype(str(FONT), 48), fill="black")
    d.text((40, 180), "Pet bowl 500ml", font=ImageFont.truetype(str(FONT), 40), fill="black")
    img.save(tmp_path / "a.jpg")
    assert [(p["text"], p["han"]) for p in chinese.read(tmp_path / "a.jpg")] == [("宠物碗防滑", True), ("Pet bowl 500ml", False)]



def test_phantom_single_letter_reads_are_ignored(monkeypatch, tmp_path):
    from types import SimpleNamespace
    Image.new("RGB", (100, 100), "white").save(tmp_path / "c.jpg")
    out = SimpleNamespace(txts=["0", "包邮"], scores=[0.9, 0.9],
                          boxes=[[[0, 0], [99, 0], [99, 99], [0, 99]], [[10, 10], [40, 10], [40, 20], [10, 20]]])
    monkeypatch.setattr(chinese, "_ocr", lambda: lambda path: out)
    assert [p["text"] for p in chinese.read(tmp_path / "c.jpg")] == ["包邮"]
