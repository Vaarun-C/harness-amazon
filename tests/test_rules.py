from harness import rules


def test_rejects_excluded_kinds():
    assert rules.text_reject("Rechargeable LED desk fan") in {"bis", "battery"}
    assert rules.text_reject("Hello Kitty lunch box") == "brand"
    assert rules.text_reject("Gold necklace for women") == "jewellery"
    assert rules.text_reject("Tactical gun holster") == "banned"


def test_keeps_plain_product():
    assert rules.text_reject("Silicone pet bowl, non-slip") is None


def test_pet_toys_allowed_kids_toys_not():
    assert rules.text_reject("Dog chew toy, rope ball") is None
    assert rules.text_reject("Cat teaser toy with feather") is None
    assert rules.text_reject("Building blocks toy set for kids") == "toys"


def test_magnifying_glass_not_breakable():
    assert rules.text_reject("Magnifying glass for reading") is None


def test_rules_text_has_rules():
    assert "R44" in rules.rules_text()
