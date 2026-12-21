import numpy as np
from PIL import Image

from harness import chinese, images, photos


def _photo(tmp_path, name="a.jpg"):
    a = np.full((400, 400, 3), 255, np.uint8)
    a[150:250, 150:250] = (200, 30, 30)  # the product
    a[20:40, 20:120] = 0  # text off the product
    Image.fromarray(a).save(tmp_path / name)
    return tmp_path / name


def _setup(monkeypatch, pieces):
    monkeypatch.setattr(chinese, "read", lambda p: pieces)
    monkeypatch.setattr(images, "product_mask", lambda im: np.asarray(im)[:, :, 0] - np.asarray(im)[:, :, 1].astype(int) > 100)
    monkeypatch.setattr(photos, "upscale", lambda paths: None)


def test_mostly_text_photo_is_dropped(tmp_path, monkeypatch):
    _setup(monkeypatch, [{"text": "尺码表", "han": True, "box": [0, i / 10, 0.5, i / 10 + 0.05]} for i in range(10)])
    r = photos.clean([_photo(tmp_path)], tmp_path / "out")
    assert r["kept"] == [] and r["dropped"][0]["why"] == "mostly text"


def test_chinese_off_the_product_is_painted_out(tmp_path, monkeypatch):
    _setup(monkeypatch, [{"text": "包邮", "han": True, "box": [0.05, 0.05, 0.3, 0.1]}])
    r = photos.clean([_photo(tmp_path)], tmp_path / "out")
    a = np.asarray(Image.open(r["kept"][0]))
    assert a[20:40, 20:120].mean() > 200 and a[200, 200, 1] < 100
    assert r["text"] == ["包邮"]


def test_chinese_on_the_product_drops_the_photo(tmp_path, monkeypatch):
    _setup(monkeypatch, [{"text": "防水", "han": True, "box": [0.4, 0.4, 0.6, 0.6]}])
    r = photos.clean([_photo(tmp_path)], tmp_path / "out")
    assert r["kept"] == [] and r["dropped"][0]["why"] == "Chinese on the product: 防水"


def test_english_text_is_kept_and_reported(tmp_path, monkeypatch):
    _setup(monkeypatch, [{"text": "ACME", "han": False, "box": [0.4, 0.4, 0.6, 0.45]}])
    r = photos.clean([_photo(tmp_path)], tmp_path / "out")
    assert len(r["kept"]) == 1 and r["text"] == ["ACME"]


def test_upscale_falls_back_to_resize(tmp_path, monkeypatch):
    def down(jpgs):
        raise ConnectionError("modal down")
    monkeypatch.setattr(photos, "_remote_upscale", down)
    p = _photo(tmp_path)
    photos.upscale([p])
    assert Image.open(p).size == (1600, 1600)
