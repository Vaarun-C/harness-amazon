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
