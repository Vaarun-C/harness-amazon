import json
import pytest

from harness import funnel, nayaglobal


def variant(vid, usd=1.0, kg=0.2):
    return {"id": vid, "options": {}, "image": f"{vid}.jpg", "price": {"amount": usd}, "weight_kg": kg, "dimensions": None}


PRODUCTS = {
    "P1": {"id": "P1", "title": "Silicone pet bowl", "brand": None, "category": {"top": "Pet Supplies"}, "images": ["a"], "variants": [variant("V1", usd=30)]},
    "P2": {"id": "P2", "title": "LED desk lamp", "brand": None, "category": {"top": "Home"}, "images": [], "variants": [variant("V2")]},
    "P3": {"id": "P3", "title": "Plain storage box", "brand": "Kingshore", "category": {"top": "Home"}, "images": [], "variants": [variant("V3")]},
    "P5": {"id": "P5", "title": "Drawer divider", "brand": "Weisiyu", "category": {"top": "Home"}, "images": ["a", "b"], "variants": [variant("V6")]},
    "P4": {"id": "P4", "title": "Kitchen sponge holder", "brand": "Other", "category": {"top": "Home"}, "images": ["x", "y"], "variants": [{**variant("V4"), "options": {"Color": "Red"}}, {**variant("V5"), "options": {"Color": "Blue"}}]},
}


@pytest.fixture
def fake(monkeypatch, tmp_path):
    calls = []

    def call(path, body):
        calls.append((path, body))
        if path == "/products/list":
            return {"products": [{"id": k} for k in PRODUCTS], "page": {"has_more": False}}
        if body["product_id"] not in PRODUCTS:
            raise nayaglobal.Gone(body["product_id"])
        return {"product": PRODUCTS[body["product_id"]]}

    monkeypatch.setattr(nayaglobal, "call", call)
    monkeypatch.setattr(funnel, "RUNS", tmp_path)
    return calls


def test_cheap_drops_by_reason(fake):
    result = funnel.cheap(["x"], target=100, existing=[])
    assert [v["id"] for v in result["kept"]] == ["V6", "V4", "V5"]
    assert result["dropped"] == {"asp>=3000": 1, "bis": 1, "brand": 1}
    assert result["kept"][0]["check_logo"] == "Weisiyu"
    kept = result["kept"][1]
    assert kept["product_id"] == "P4" and kept["title"] == "Kitchen sponge holder" and kept["asp"] > 0


def test_cheap_stops_at_target(fake):
    funnel.cheap(["x"], target=1, existing=[])
    assert sum(1 for path, _ in fake if path == "/products/detail") == 4
    fake.clear()
    PRODUCTS["P0"] = {**PRODUCTS["P4"], "id": "P0", "variants": [variant("V0")]}
    try:
        result = funnel.cheap(["x"], target=1, existing=[])
    finally:
        del PRODUCTS["P0"]
    assert len(result["kept"]) == 1


def test_cheap_skips_existing_bets(fake):
    result = funnel.cheap(["x"], target=100, existing=[{"variant_id": "V4"}])
    assert [v["id"] for v in result["kept"]] == ["V6", "V5"]


def test_still_there(fake):
    assert nayaglobal.still_there("P4", "V5")
    assert not nayaglobal.still_there("P4", "V9")
    assert not nayaglobal.still_there("P9", "V1")


def test_404_with_html_body_is_gone(monkeypatch):
    class Reply:
        status_code = 404
        def json(self):
            raise ValueError("not json")
    monkeypatch.setattr(nayaglobal.httpx, "post", lambda *a, **k: Reply())
    monkeypatch.setattr(nayaglobal, "env", lambda n: "k")
    with pytest.raises(nayaglobal.Gone):
        nayaglobal.call("/products/detail", {"product_id": "P"})


def test_cheap_caps_each_query(fake):
    result = funnel.cheap(["x", "y"], target=100, existing=[], per_query=2)
    assert [v["id"] for v in result["kept"]] == ["V6", "V4"]


def test_rate_limit_waits_and_retries(monkeypatch):
    replies = [{"success": False, "error": {"code": "RATE_LIMITED"}}, {"success": True, "data": {"ok": 1}}]

    class Reply:
        status_code = 429
        def json(self):
            return replies.pop(0)
    waits = []
    monkeypatch.setattr(nayaglobal.httpx, "post", lambda *a, **k: Reply())
    monkeypatch.setattr(nayaglobal, "env", lambda n: "k")
    monkeypatch.setattr(nayaglobal.time, "sleep", waits.append)
    assert nayaglobal.call("/products/detail", {"product_id": "P"}) == {"ok": 1} and waits


def test_next_batch_skips_tried_and_remembers(fake, cloud):
    first = funnel.next_batch(["x"], size=2, existing=[])
    assert [v["id"] for v in first] == ["V6", "V4"]
    state = cloud.data("tried")
    assert state["variants"]["V1"] == "asp>=3000" and state["variants"]["V6"] == "sent"
    second = funnel.next_batch(["x"], size=2, existing=[])
    assert [v["id"] for v in second] == ["V5"]
    assert funnel.next_batch(["x"], size=2, existing=[]) == []


def test_reject_few_photos():
    v = {**variant("V9"), "title": "Box", "brand": None, "images": ["a"]}
    assert funnel.reject(v) == "few photos"
    assert funnel.reject({**v, "images": ["a", "b"]}) is None


def test_next_batch_shares_size_across_terms(fake, cloud):
    kept = funnel.next_batch(["x", "y"], size=2, existing=[])
    assert [(v["id"], v["term"]) for v in kept] == [("V6", "x"), ("V4", "y")]


def test_supplier_brand_read_off_photos():
    from harness.funnel import brand_on_photos
    assert brand_on_photos("DADAGOU", ["DaDaGou", "N"])
    assert not brand_on_photos("Mori flute Meow", ["TORASI EMPUS"])
    assert not brand_on_photos("Q", ["Q"])  # too short to tell


def test_next_batch_drops_siblings_without_options(fake, cloud, monkeypatch):
    monkeypatch.setitem(PRODUCTS, "P6", {"id": "P6", "title": "Cat bed", "brand": None, "category": {"top": "Pet"}, "images": ["a", "b"],
                                         "variants": [variant("V7"), variant("V8")]})
    kept = funnel.next_batch(["x"], size=10, existing=[])
    assert "V7" not in [v["id"] for v in kept] and cloud.data("tried")["variants"]["V7"] == "no options"


def test_social_app_watermark_counts_as_brand():
    assert funnel.brand_on_photos("", ["小红书号4293435907 = Xiaohongshu ID"])
    assert not funnel.brand_on_photos("", ["Soft fleece"])


def test_shared_photos_marks_colours_without_their_own():
    vs = [{"id": "a", "options": {"Color": "Rabbit"}, "photos": ["w/1.jpg", "w/2.jpg"]},
          {"id": "b", "options": {"Color": "Bear"}, "photos": ["w/2.jpg", "w/1.jpg"]},
          {"id": "c", "options": {"Color": "Striped"}, "photos": ["w/9.jpg", "w/1.jpg"]}]
    assert funnel.shared_photos(vs) == {"a", "b"}


def test_shared_photos_ignores_sizes_written_in_any_option():
    vs = [{"id": "a", "options": {"Color": "S about 45 cm", "Specifications": "Husky"}, "photos": ["1.jpg"]},
          {"id": "b", "options": {"Color": "M about 55 cm", "Specifications": "Husky"}, "photos": ["1.jpg"]}]
    assert funnel.shared_photos(vs) == set()


def test_brand_misread_by_ocr_still_counts():
    assert funnel.brand_on_photos("DADAGOU", ["DaDaGon"])
    assert not funnel.brand_on_photos("DADAGOU", ["Daisy print"])
    assert not funnel.brand_on_photos("Mori", ["More warmth"])


def test_siblings_takes_untried_variants_of_bet_products(fake, cloud, monkeypatch):
    monkeypatch.setattr(funnel.bets, "load", lambda: [{"variant_id": "V4"}])
    kept = funnel.siblings(["P4"])
    assert [(v["id"], v["term"]) for v in kept] == [("V5", "siblings of P4")]
    assert funnel.siblings(["P4"]) == []


def test_a_cj_run_searches_only_cj_and_keeps_its_own_pages(fake, cloud):
    from harness import run
    run.start("nayaglobal_cj", "amazon_in_eshwar")
    assert funnel.next_batch(["x"], size=9, existing=[], platform=run.platform())
    assert next(body for path, body in fake if path == "/products/list")["platform_code"] == "cj"
    assert cloud.data("tried")["pages"] == {"cj: x": 0}


def test_siblings_skip_a_product_gone(fake, cloud):
    assert [v["id"] for v in funnel.siblings(["P9", "P4"])] == ["V4", "V5"]
