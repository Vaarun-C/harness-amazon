import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from harness import images


def picture(path, box, size=(800, 600)):
    a = np.full((size[1], size[0], 3), 255, np.uint8)
    x0, y0, x1, y1 = box
    a[y0:y1, x0:x1] = (30, 60, 200)
    Image.fromarray(a).save(path)
    return str(path)


def test_inpaint_removes_box(tmp_path):
    src = picture(tmp_path / "a.png", (100, 100, 700, 500))
    a = np.array(Image.open(src)); a[280:320, 380:420] = 0; Image.fromarray(a).save(src)
    out = str(tmp_path / "b.jpg")
    images.prep(src, out, mode="pad", inpaint=[[0.45, 0.45, 0.55, 0.55]])
    b = np.asarray(Image.open(out).convert("RGB")).astype(int)
    assert (b == 0).all(axis=2).sum() == 0


def test_pad_makes_white_square(tmp_path):
    src = picture(tmp_path / "a.png", (50, 50, 300, 200))
    info = images.prep(src, str(tmp_path / "b.jpg"), mode="pad")
    assert Image.open(tmp_path / "b.jpg").size == (1600, 1600)
    assert info["border_pure_white"]


def test_qa_main_flags_cut_off(tmp_path):
    assert "cut_off" in images.qa_main(picture(tmp_path / "a.png", (0, 100, 500, 500), (600, 600)))
    good = picture(tmp_path / "g.png", (120, 120, 1480, 1480), (1600, 1600))
    assert images.qa_main(good) == []


def test_qa_main_flags_not_white(tmp_path):
    p = tmp_path / "g.jpg"
    Image.new("RGB", (1600, 1600), (230, 230, 230)).save(p)
    assert "not_white" in images.qa_main(str(p))


def test_is_white(tmp_path):
    assert images.is_white(picture(tmp_path / "a.png", (100, 100, 700, 500)))
    p = tmp_path / "g.png"
    Image.new("RGB", (400, 400), (200, 180, 150)).save(p)
    assert not images.is_white(str(p))


def test_sheet_and_grid(tmp_path):
    paths = [picture(tmp_path / f"{i}.png", (10, 10, 100, 100)) for i in range(3)]
    assert Image.open(images.sheet(paths)).size[0] > 0
    assert Image.open(images.grid(paths[0])).size == (800, 600)


def test_ai_edit_stops_at_cap(tmp_path, monkeypatch):
    log = tmp_path / "ai.jsonl"
    log.write_text(json.dumps({"usage": {"cost": 9.95}}) + "\n")
    monkeypatch.setattr(images, "AI_LOG", log)
    monkeypatch.setattr(images.httpx, "post", lambda *a, **k: pytest.fail("no HTTP call expected"))
    with pytest.raises(RuntimeError, match="cap"):
        images.ai_edit("make it red", [], str(tmp_path / "o.png"))


def test_qa_main_passes_straight_edged_product(tmp_path):
    p = tmp_path / "glove.png"
    im = Image.new("RGB", (1600, 1600), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((300, 200, 1300, 1300), fill=(150, 150, 200))
    d.polygon([(700, 1300), (900, 1300), (800, 1400)], fill=(150, 150, 200))
    im.save(p)
    assert images.qa_main(str(p)) == []
