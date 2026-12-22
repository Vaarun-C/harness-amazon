import shutil

import numpy as np
from PIL import Image

from harness import chinese, images, photos, recolour, translate


def _photo(tmp_path, name="a.jpg", product=(200, 30, 30)):
    a = np.full((400, 400, 3), 255, np.uint8)
    a[150:250, 150:250] = product
    a[20:40, 20:120] = 0  # text off the product
    Image.fromarray(a).save(tmp_path / name)
    return str(tmp_path / name)


def _setup(monkeypatch, pieces):
    monkeypatch.setattr(chinese, "read", lambda p: pieces)
    monkeypatch.setattr(images, "product_mask", lambda im: np.asarray(im)[:, :, 0] - np.asarray(im)[:, :, 1].astype(int) > 100)
    monkeypatch.setattr(photos, "upscale", lambda paths: None)
    monkeypatch.setattr(chinese, "prefetch", lambda paths: None)
    monkeypatch.setattr(images, "prefetch_masks", lambda paths: None)
    monkeypatch.setattr(translate, "english", lambda texts: {t: "free shipping" for t in texts})


def test_chinese_off_the_product_is_written_in_english(tmp_path, monkeypatch):
    _setup(monkeypatch, [{"text": "包邮", "han": True, "box": [0.05, 0.05, 0.3, 0.1]}])
    p = _photo(tmp_path)
    r = photos.clean([p], tmp_path / "out")[p]
    plain, written = np.asarray(Image.open(r["plain"])), np.asarray(Image.open(r["out"]))
    assert plain[20:40, 20:120].mean() > 200 and plain[200, 200, 1] < 100
    assert written[20:40, 20:120].mean() < plain[20:40, 20:120].mean()  # English drawn where the Chinese was
    assert r["text"] == ["包邮"]


def test_main_photo_gets_no_english(tmp_path, monkeypatch):
    _setup(monkeypatch, [{"text": "包邮", "han": True, "box": [0.05, 0.05, 0.3, 0.1]}])
    a, b = _photo(tmp_path, "a.jpg"), _photo(tmp_path, "b.jpg", (201, 30, 30))
    monkeypatch.setattr(images, "fetch", lambda v: [a, b])
    monkeypatch.setattr(images, "WORK", tmp_path)
    monkeypatch.setattr(recolour, "carriers", lambda own: {})
    r = photos.for_product([{"id": "v", "product_id": "p"}])["v"]
    assert r["kept"][0].endswith("_plain.jpg") and r["translated"] == [r["kept"][1]]


def test_chinese_on_the_product_drops_the_photo(tmp_path, monkeypatch):
    _setup(monkeypatch, [{"text": "防水", "han": True, "box": [0.4, 0.4, 0.6, 0.6]}])
    p = _photo(tmp_path)
    assert photos.clean([p], tmp_path / "out")[p]["why"] == "Chinese on the product: 防水"


def test_same_photo_is_cleaned_once(tmp_path, monkeypatch):
    calls = []
    _setup(monkeypatch, [])
    real = photos._clean_one
    monkeypatch.setattr(photos, "_clean_one", lambda p, out: calls.append(p) or real(p, out))
    a = _photo(tmp_path, "a.jpg")
    b = str(tmp_path / "b.jpg")
    shutil.copy(a, b)
    r = photos.clean([a, b], tmp_path / "out")
    assert len(calls) == 1 and r[a]["out"] == r[b]["out"]


def test_upscale_falls_back_to_resize(tmp_path, monkeypatch):
    def down(jpgs):
        raise ConnectionError("modal down")
    monkeypatch.setattr(photos, "_remote_upscale", down)
    p = _photo(tmp_path)
    photos.upscale([p])
    assert Image.open(p).size == (1600, 1600)


def test_other_colour_photo_is_recoloured_or_dropped(tmp_path, monkeypatch):
    _setup(monkeypatch, [])
    own = {"red": _photo(tmp_path, "red.jpg"), "blue": _photo(tmp_path, "blue.jpg", (30, 30, 200)),
           "green": _photo(tmp_path, "green.jpg", (30, 200, 30))}
    shared = _photo(tmp_path, "shared.jpg", (30, 30, 201))
    monkeypatch.setattr(images, "fetch", lambda v: [own[v["id"]], shared])
    monkeypatch.setattr(images, "WORK", tmp_path)
    R, B, G = np.array([50., 70, 50]), np.array([30., 20, -70]), np.array([60., -60, 50])
    monkeypatch.setattr(recolour, "carriers", lambda own: {"red": R, "blue": B, "green": G})
    monkeypatch.setattr(recolour, "which", lambda c, p: B)
    monkeypatch.setattr(recolour, "recolour", lambda src, frm, to, out: str(out) if to is R else None)
    r = photos.for_product([{"id": "red", "product_id": "p"}, {"id": "blue", "product_id": "p"},
                            {"id": "green", "product_id": "p"}])
    assert r["red"]["recoloured"] == [str(tmp_path / "red" / "recoloured_02.jpg")]
    assert r["red"]["kept"][1] == r["red"]["recoloured"][0]
    assert r["blue"]["recoloured"] == [] and len(r["blue"]["kept"]) == 2
    assert r["green"]["dropped"] == [{"photo": shared, "why": "shows another colour only"}]
