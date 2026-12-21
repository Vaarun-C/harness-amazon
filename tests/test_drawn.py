import numpy as np
from PIL import Image

from harness import drawn, images


def _photo(tmp_path, name, colour=(200, 30, 30)):
    a = np.full((400, 400, 3), 255, np.uint8)
    a[100:300, 50:350] = colour  # a wide product
    Image.fromarray(a).save(tmp_path / name)
    return str(tmp_path / name)


def _setup(monkeypatch):
    def cutout(im):
        a = np.asarray(im)
        ys, xs = np.where(a.min(2) < 240)
        return Image.fromarray(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    monkeypatch.setattr(images, "_cutout", cutout)
    monkeypatch.setattr(images, "product_mask", lambda im: np.asarray(im).min(2) < 240)


def test_accent_is_the_product_colour_darkened_for_text(tmp_path, monkeypatch):
    _setup(monkeypatch)
    r, g, b = drawn.accent(_photo(tmp_path, "a.jpg", (250, 150, 150)))
    assert r > g + 40 and r > b + 40 and max(r, g, b) < 200


def test_grey_product_gets_a_dark_grey_accent(tmp_path, monkeypatch):
    _setup(monkeypatch)
    r, g, b = drawn.accent(_photo(tmp_path, "a.jpg", (200, 200, 200)))
    assert max(r, g, b) - min(r, g, b) < 10 and max(r, g, b) < 100


def test_size_image_has_arrows_beside_the_product(tmp_path, monkeypatch):
    _setup(monkeypatch)
    out = drawn.size_image(_photo(tmp_path, "a.jpg", (250, 150, 150)), tmp_path / "size.jpg", [30, 20], 30, 20)
    a = np.asarray(Image.open(out)).astype(int)
    assert a.shape == (1600, 1600, 3)
    rows = np.where(((a[..., 0] > 230) & (a[..., 1] > 120) & (a[..., 1] < 180)).sum(1) > 300)[0]  # rows of product
    below = a[rows.max() + 20:, :, :]
    assert ((255 - below).sum(2) > 150).any()  # the width arrow and its label sit under the product


def test_box_image_shows_every_item(tmp_path, monkeypatch):
    _setup(monkeypatch)
    items = [{"photo": _photo(tmp_path, "a.jpg"), "count": 1, "name": "Bowl"},
             {"photo": _photo(tmp_path, "b.jpg", (30, 30, 200)), "count": 2, "name": "Pad"}]
    a = np.asarray(Image.open(drawn.box_image(items, tmp_path / "box.jpg"))).astype(int)
    assert ((a[..., 0] - a[..., 2]) > 100).any() and ((a[..., 2] - a[..., 0]) > 100).any()


def test_crop_picks_part_of_the_photo(tmp_path, monkeypatch):
    _setup(monkeypatch)
    items = [{"photo": _photo(tmp_path, "a.jpg"), "crop": [0, 0, 0.1, 1], "count": 1, "name": "Nothing"}]
    try:
        drawn.box_image(items, tmp_path / "box.jpg")
        assert False, "a crop with no product should fail"
    except ValueError:
        pass


def test_labels_use_only_letters_the_font_has():
    assert "×" not in drawn.dims_text([13.7, 10, 4.5]) and drawn.dims_text([13.7, 10, 4.5]) == "13.7 x 10 x 4.5 cm"


def test_height_arrow_is_optional(tmp_path, monkeypatch):
    _setup(monkeypatch)
    out = drawn.size_image(_photo(tmp_path, "a.jpg", (250, 150, 150)), tmp_path / "s.jpg", [30, 10, 20], 30)
    a = np.asarray(Image.open(out)).astype(int)
    pink = (a[..., 0] > 230) & (a[..., 1] > 120) & (a[..., 1] < 180)
    rows, cols = np.where(pink.sum(1) > 300)[0], np.where(pink.sum(0) > 300)[0]
    right = a[rows.min():rows.max(), cols.max() + 20:, :]
    assert not ((255 - right).sum(2) > 150).any()


def test_clear_parts_are_kept_whole(tmp_path, monkeypatch):
    def cutter(im):
        raise AssertionError("the background cutter loses clear parts; drawn images trim the white border instead")
    monkeypatch.setattr(images, "_cutout", cutter)
    a = np.full((400, 400, 3), 255, np.uint8)
    a[100:300, 100:300] = (235, 238, 240)  # a clear plate, barely off white
    a[150:250, 190:210] = (120, 120, 120)  # the metal hook on it
    Image.fromarray(a).save(tmp_path / "clear.jpg")
    im = drawn._cut(str(tmp_path / "clear.jpg"))
    assert im.size[0] >= 195 and im.size[1] >= 195
