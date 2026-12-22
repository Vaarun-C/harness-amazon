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


def test_feature_rows_alternate_sides(tmp_path, monkeypatch):
    _setup(monkeypatch)
    items = [{"photo": _photo(tmp_path, "a.jpg"), "crop": [0, 0.2, 1, 0.8], "title": "Thick rim", "text": "Easy to hold"},
             {"photo": _photo(tmp_path, "b.jpg", (30, 30, 200)), "title": "Wipes clean", "text": "Smooth plastic"}]
    a = np.asarray(Image.open(drawn.features_image(items, tmp_path / "f.jpg"))).astype(int)
    red, blue = np.where((a[..., 0] - a[..., 2]) > 100), np.where((a[..., 2] - a[..., 0]) > 100)
    assert red[1].mean() < 800 < blue[1].mean() and red[0].mean() < blue[0].mean()


def test_wrap_keeps_every_line_inside_the_width():
    from PIL import ImageDraw
    draw = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lines = drawn.wrap(draw, "Holds the ground coffee and wipes clean easily after every single use", drawn._font(46), 500)
    assert len(lines) > 1 and all(draw.textlength(l, font=drawn._font(46)) <= 500 for l in lines)
    assert " ".join(lines) == "Holds the ground coffee and wipes clean easily after every single use"


def test_steps_run_left_to_right_and_note_another_colour(tmp_path, monkeypatch):
    _setup(monkeypatch)
    steps = [{"photo": _photo(tmp_path, "a.jpg"), "text": "Scrub the pan"}, {"photo": _photo(tmp_path, "b.jpg", (30, 30, 200)), "text": "Rinse"}]
    a = np.asarray(Image.open(drawn.steps_image(steps, tmp_path / "s.jpg", shown_in="pink"))).astype(int)
    red, blue = np.where((a[..., 0] - a[..., 2]) > 100), np.where((a[..., 2] - a[..., 0]) > 100)
    assert red[1].mean() < 800 < blue[1].mean()
    assert a[1500:, 1100:].min() < 200  # the "Shown in pink" note


def test_inuse_image_fills_the_width_above_its_caption(tmp_path, monkeypatch):
    a = np.asarray(Image.open(drawn.inuse_image(_photo(tmp_path, "a.jpg", (30, 160, 30)), tmp_path / "u.jpg", "Hangs on the rail"))).astype(int)
    assert a.shape[:2] == (1600, 1600) and a[700, :, 1].max() - a[700, :, 0].min() > 100 and a[1450:].min() < 150


def test_family_image_shows_every_option(tmp_path):
    mains = [_photo(tmp_path, "r.jpg"), _photo(tmp_path, "b.jpg", (30, 30, 200)), _photo(tmp_path, "g.jpg", (30, 160, 30))]
    a = np.asarray(Image.open(drawn.family_image(mains, ["Red", "Blue", "Green"], tmp_path / "f.jpg"))).astype(int)
    for colour in ((200, 30, 30), (30, 30, 200), (30, 160, 30)):
        assert (np.abs(a - colour).sum(2) < 60).sum() > 1000


def test_size_chart_draws_a_square(tmp_path):
    from PIL import Image
    from harness import drawn
    src = tmp_path / "p.jpg"
    Image.new("RGB", (400, 400), "white").save(src)
    im = Image.new("RGB", (400, 400), "white")
    im.paste((40, 160, 60), (100, 100, 300, 300))
    im.save(src)
    out = drawn.size_chart(str(src), tmp_path / "c.jpg", [["Size", "Chest"], ["S", "35 cm"], ["M", "40 cm"]], "Measure the chest")
    assert Image.open(out).size == (1600, 1600)
