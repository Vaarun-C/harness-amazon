import numpy as np
from PIL import Image

from harness import images, recolour

RED, BLUE, GREY = (200, 40, 40), (40, 70, 200), (150, 150, 150)


def _hook(tmp_path, name, plate, noise=0):
    a = np.full((300, 300, 3), 255, np.uint8)
    a[50:250, 50:250] = plate
    if noise:
        a[50:250, 50:250] = np.clip(a[50:250, 50:250] + np.random.default_rng(1).integers(-noise, noise, (200, 200, 3)), 0, 255)
    a[120:180, 130:170] = GREY  # the hook, same on every variant
    Image.fromarray(a.astype(np.uint8)).save(tmp_path / name)
    return str(tmp_path / name)


def _lineup(tmp_path):
    a = np.full((300, 300, 3), 255, np.uint8)
    a[50:250, 20:140], a[50:250, 160:280] = RED, BLUE
    Image.fromarray(a).save(tmp_path / "lineup.jpg")
    return str(tmp_path / "lineup.jpg")


def _setup(monkeypatch):
    monkeypatch.setattr(images, "product_mask", lambda im: np.asarray(im).min(2) < 240)


def test_finds_the_part_that_changes_colour(tmp_path, monkeypatch):
    _setup(monkeypatch)
    c = recolour.carriers({"red": _hook(tmp_path, "r.jpg", RED), "blue": _hook(tmp_path, "b.jpg", BLUE)})
    assert set(c) == {"red", "blue"}
    assert np.allclose(recolour.which(c, _hook(tmp_path, "r2.jpg", RED)), c["red"])
    assert np.allclose(recolour.which(c, _hook(tmp_path, "b2.jpg", BLUE)), c["blue"])


def test_lineup_shows_no_single_colour(tmp_path, monkeypatch):
    _setup(monkeypatch)
    c = recolour.carriers({"red": _hook(tmp_path, "r.jpg", RED), "blue": _hook(tmp_path, "b.jpg", BLUE)})
    assert recolour.which(c, _lineup(tmp_path)) is None


def test_recolours_the_plate_and_leaves_the_hook(tmp_path, monkeypatch):
    _setup(monkeypatch)
    c = recolour.carriers({"red": _hook(tmp_path, "r.jpg", RED), "blue": _hook(tmp_path, "b.jpg", BLUE)})
    out = recolour.recolour(_hook(tmp_path, "b2.jpg", BLUE), c["blue"], c["red"], tmp_path / "out.jpg")
    a = np.asarray(Image.open(out)).astype(int)
    assert np.abs(a[80, 80] - RED).max() < 25
    assert np.abs(a[150, 150] - GREY).max() < 10


def test_textured_part_is_not_recoloured(tmp_path, monkeypatch):
    _setup(monkeypatch)
    c = recolour.carriers({"red": _hook(tmp_path, "r.jpg", RED), "blue": _hook(tmp_path, "b.jpg", BLUE)})
    assert recolour.recolour(_hook(tmp_path, "b2.jpg", BLUE, noise=90), c["blue"], c["red"], tmp_path / "o.jpg") is None


def test_single_variant_has_no_colour_part(tmp_path, monkeypatch):
    _setup(monkeypatch)
    assert recolour.carriers({"red": _hook(tmp_path, "r.jpg", RED)}) == {}


def test_variant_whose_own_photo_is_a_lineup_is_left_out(tmp_path, monkeypatch):
    _setup(monkeypatch)
    c = recolour.carriers({"red": _hook(tmp_path, "r.jpg", RED), "blue": _hook(tmp_path, "b.jpg", BLUE),
                           "mixed": _lineup(tmp_path)})
    assert set(c) == {"red", "blue"}


def test_shadow_of_the_part_is_recoloured_too(tmp_path, monkeypatch):
    _setup(monkeypatch)
    c = recolour.carriers({"red": _hook(tmp_path, "r.jpg", RED), "blue": _hook(tmp_path, "b.jpg", BLUE)})
    src = _hook(tmp_path, "b2.jpg", BLUE)
    a = np.asarray(Image.open(src)).copy()
    shade = np.clip(1 - np.abs(np.arange(300) - 75) / 40, 0, 1)[:, None, None] * 0.6  # a soft shadow band
    a = (a * (1 - shade * (a.min(2, keepdims=True) < 240))).astype(np.uint8)
    Image.fromarray(a).save(src)
    out = np.asarray(Image.open(recolour.recolour(src, c["blue"], c["red"], tmp_path / "o.jpg"))).astype(int)
    r, g, b = out[75, 150]
    assert r > 2 * b


def test_grey_parts_are_not_recoloured(tmp_path, monkeypatch):
    _setup(monkeypatch)
    c = recolour.carriers({"red": _hook(tmp_path, "r.jpg", RED), "grey": _hook(tmp_path, "g.jpg", (30, 30, 30))})
    assert recolour.recolour(_hook(tmp_path, "g2.jpg", (30, 30, 30)), c["grey"], c["red"], tmp_path / "o.jpg") is None


def test_same_colour_in_two_sizes_still_has_a_colour_part(tmp_path, monkeypatch):
    _setup(monkeypatch)
    c = recolour.carriers({"red-s": _hook(tmp_path, "r1.jpg", RED), "red-l": _hook(tmp_path, "r2.jpg", RED),
                           "blue-s": _hook(tmp_path, "b1.jpg", BLUE)})
    assert set(c) == {"red-s", "red-l", "blue-s"}
    assert np.allclose(recolour.which(c, _hook(tmp_path, "r3.jpg", RED)), c["red-s"], atol=3)
