from harness import price


def test_asp_matches_spec_example():
    assert price.asp(20 / 7.2, 0.5) == 2239


def test_margin_switches_at_500():
    assert price.asp(0, 0) == round((97 * 1.2441 + 100) * 1.25)


def test_volumetric_beats_actual():
    assert price.chargeable_kg(0.2, {"length": 40, "width": 30, "height": 10}) == 2.4


def test_missing_dims_uses_weight():
    assert price.chargeable_kg(0.3, None) == 0.3


def test_viable_reasons():
    assert price.viable({"price": {"amount": 30}, "weight_kg": 0.5, "dimensions": None}) == (False, "asp>=3000")
    assert price.viable({"price": {"amount": 1}, "weight_kg": None, "dimensions": None}) == (False, "no weight")


def test_viable_adds_price_fields():
    v = {"price": {"amount": 20 / 7.2}, "weight_kg": 0.5, "dimensions": None}
    assert price.viable(v) == (True, "")
    assert (v["kg"], v["asp"]) == (0.5, 2239)


def test_incomplete_dims_treated_as_missing():
    assert price.chargeable_kg(0.3, {"length": 10, "width": None, "height": 5}) == 0.3
    assert price.chargeable_kg(0.3, {"length": 10}) == 0.3


def test_missing_weight_uses_volumetric():
    v = {"price": {"amount": 1}, "weight_kg": None, "dimensions": {"length": 10, "width": 10, "height": 10}}
    assert price.viable(v) == (True, "") and v["kg"] == 0.2


def test_option_sizes_count_for_weight():
    v = {"price": {"amount": 1}, "weight_kg": 0.05, "dimensions": None, "options": {"Dimensions": '55*15*28 "Crystal super soft'}}
    assert price.viable(v) == (False, "asp>=3000") and v["kg"] == 4.62
    v = {"price": {"amount": 1}, "weight_kg": 0.2, "dimensions": None, "options": {"Size": "100x50x20mm"}}
    assert price.viable(v) == (True, "") and v["kg"] == 0.2
    v = {"price": {"amount": 1}, "weight_kg": 0.05, "dimensions": None, "options": {"Spec": "regular 0.10*20mm"}}
    assert price.viable(v) == (True, "") and v["kg"] == 0.05


def test_rate_falls_back_to_the_last_one_fetched(tmp_path, monkeypatch):
    import httpx
    monkeypatch.undo()
    monkeypatch.setattr(price, "FX_SAVED", tmp_path / "fx.json")
    monkeypatch.setattr(httpx, "get", lambda *a, **k: httpx.Response(200, json={"rates": {"CNY": 6.7}, "date": "2026-12-21"}, request=httpx.Request("GET", "x")))
    price._usd_to_rmb.cache_clear()
    assert price.usd_to_rmb() == 6.7
    def down(*a, **k):
        raise httpx.ConnectError("down")
    monkeypatch.setattr(httpx, "get", down)
    price._usd_to_rmb.cache_clear()
    assert price.usd_to_rmb() == 6.7
