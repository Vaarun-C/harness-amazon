from harness import amazon

IN = "A21TJRUUN4KGV"


def test_offer_attributes():
    a = amazon.offer_attributes(2239)
    stock = a["fulfillment_availability"][0]
    assert stock["quantity"] == 1 and stock["lead_time_to_ship_max_days"] == 25
    offer = a["purchasable_offer"][0]
    assert offer["marketplace_id"] == IN and offer["currency"] == "INR"
    assert offer["our_price"][0]["schedule"][0]["value_with_tax"] == 2239
    assert offer["maximum_retail_price"][0]["schedule"][0]["value_with_tax"] == 2239


def test_brand_by_category():
    assert amazon.brand({"top": "Pet Supplies"}, "Bowl") == "BLUETAILS"
    assert amazon.brand({"top": "Home"}, "Dog chew toy") == "BLUETAILS"
    assert amazon.brand({"top": "Automobiles & Motorcycles"}, "Seat cushion") == "BLUEGEARS"
    assert amazon.brand({"top": "Home"}, "Car phone holder") == "BLUEGEARS"
    assert amazon.brand({"top": "Storage Furniture"}, "Drawer divider") == "BlueSailor"


def test_listing_attributes_follow_conventions():
    listing = {"title": "BlueSailor Box | Plastic", "bullets": ["A"] * 5, "description": "d", "keywords": "k",
               "hsn": "39249090", "weight_g": 120, "extra": {"color": [{"value": "Blue"}]}}
    a = amazon.listing_attributes("101", listing, "BlueSailor", 499, ["https://x/1.jpg", "https://x/2.jpg"])
    assert a["item_name"][0] == {"value": "BlueSailor Box | Plastic", "marketplace_id": IN, "language_tag": "en_IN"}
    assert len(a["bullet_point"]) == 5
    assert a["brand"][0]["value"] == "BlueSailor" and a["manufacturer"][0]["value"] == "BlueSailor"
    assert a["supplier_declared_has_product_identifier_exemption"][0]["value"] is True
    assert a["model_number"][0]["value"] == "101"
    assert a["importer_contact_information"][0]["value"] == "Globali,Delhi"
    assert a["main_product_image_locator"][0]["media_location"] == "https://x/1.jpg"
    assert a["other_product_image_locator_1"][0]["media_location"] == "https://x/2.jpg"
    assert a["color"] == [{"value": "Blue", "marketplace_id": IN}]
    assert a["fulfillment_availability"][0]["quantity"] == 1
    assert "model_name" not in a
    assert a["part_number"][0]["value"] == "101"
    assert a["supplier_declared_dg_hz_regulation"][0]["value"] == "not_applicable"
    assert a["number_of_items"][0]["value"] == 1
    assert a["unit_count"][0]["type"]["value"] == "count"
    assert a["item_weight"][0] == {"value": 120, "unit": "grams", "marketplace_id": IN}
