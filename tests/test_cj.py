import pytest

from harness import cj
from harness.nayaglobal import Gone

PRODUCT = {"pid": "P-1", "productNameEn": "Dog brush", "status": "3", "bigImage": "a.jpg", "productImageSet": ["a.jpg", "b.jpg", "c.jpg"],
           "categoryName": "Pet Supplies > Grooming", "productKeyEn": "Color-Size", "materialNameEnSet": ["Plastic"],
           "variants": [{"vid": "V-1", "variantKey": "Black-XL", "variantImage": "v.jpg", "variantSellPrice": 1.5,
                         "variantWeight": 200.0, "variantLength": 300, "variantWidth": 100, "variantHeight": 50}]}


@pytest.fixture
def api(monkeypatch):
    replies = {"/product/query": PRODUCT,
               "/product/listV2": {"totalPages": 1, "content": [{"productList": [{"id": "P-1", "nameEn": "Dog brush"}]}]},
               "/product/variant/queryByVid": {"vid": "V-1", "variantSellPrice": 1.6, "inventories": [{"countryCode": "CN", "totalInventory": 9}]}}
    monkeypatch.setattr(cj, "call", lambda path, params: replies[path])
    return replies


def test_variant_in_the_harness_shape(api):
    [v] = cj.variants("P-1")
    assert v["options"] == {"Color": "Black", "Size": "XL"} and v["price"]["amount"] == 1.5 and v["weight_kg"] == 0.2
    assert v["dimensions"] == {"length": 30, "width": 10, "height": 5} and v["category"] == {"top": "Pet Supplies"}


def test_option_with_its_own_dash_stays_whole():
    assert cj._options("Color", "Blue-green") == {"Option": "Blue-green"}


def test_product_off_sale_is_gone(api):
    api["/product/query"] = PRODUCT | {"status": "2"}
    with pytest.raises(Gone):
        cj.variants("P-1")


def test_current_needs_stock_in_china(api):
    assert cj.current("P-1", "V-1")["price"]["amount"] == 1.6
    api["/product/variant/queryByVid"]["inventories"] = [{"countryCode": "US", "totalInventory": 9}]
    assert cj.current("P-1", "V-1") is None


def test_call_waits_when_too_fast_and_spots_gone(monkeypatch):
    replies = [{"code": 1600200, "result": False}, {"code": 200, "result": True, "data": 1}, {"code": 1602003, "result": False}]
    monkeypatch.setattr(cj, "_token", lambda: "t")
    monkeypatch.setattr(cj.time, "sleep", lambda s: None)
    monkeypatch.setattr(cj.httpx, "get", lambda *a, **k: type("R", (), {"json": lambda self: replies.pop(0)})())
    assert cj.call("/x", {}) == 1
    with pytest.raises(Gone):
        cj.call("/x", {})
