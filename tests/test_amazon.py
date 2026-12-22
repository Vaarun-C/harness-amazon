from harness import amazon

IN = "A21TJRUUN4KGV"


def test_offer_attributes():
    a = amazon.offer_attributes(2239)
    stock = a["fulfillment_availability"][0]
    assert stock["quantity"] == 1 and stock["lead_time_to_ship_max_days"] == 21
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


def test_orders_since_names_marketplace(monkeypatch):
    seen = []

    def call(method, path, params=None, json=None):
        seen.append(params)
        if path.endswith("/orderItems"):
            return {"payload": {"OrderItems": [{"SellerSKU": "V1", "QuantityOrdered": 1}]}}
        return {"payload": {"Orders": [{"AmazonOrderId": "O1", "OrderStatus": "Shipped", "PurchaseDate": "2027-01-30T10:00:00Z"}]}}

    monkeypatch.setattr(amazon, "call", call)
    monkeypatch.setattr(amazon.time, "sleep", lambda s: None)
    assert amazon.orders_since("2027-01-01") == [{"sku": "V1", "order_id": "O1", "status": "Shipped", "date": "2027-01-30", "units": 1}]
    assert seen[0]["MarketplaceIds"] == IN


def test_traffic_by_child_asin(monkeypatch):
    monkeypatch.setattr(amazon, "_report", lambda kind, options, start, end: options == {"dateGranularity": "DAY", "asinGranularity": "CHILD"} and
                        {"salesAndTrafficByAsin": [{"childAsin": "B1", "trafficByAsin": {"sessions": 5}}, {"childAsin": "B2", "trafficByAsin": {"sessions": 0}}]})
    assert amazon.traffic("2027-01-01", "2027-01-31") == {"B1": 5, "B2": 0}


def test_skus_for_asins(monkeypatch):
    seen = []

    def call(method, path, params=None, json=None):
        seen.append(params)
        return {"items": [{"sku": "S1", "summaries": [{"asin": "B1"}]}]}

    monkeypatch.setattr(amazon, "call", call)
    assert amazon.skus_for(["B1", "B2"]) == {"B1": "S1"}
    assert seen[0]["identifiers"] == "B1,B2" and seen[0]["identifiersType"] == "ASIN"


def test_brand_no_substring_matches():
    assert amazon.brand({"top": "Home"}, "Round Carpet Rug") == "BlueSailor"
    assert amazon.brand({"top": "Lights"}, "Auto Rotating Night Light") == "BlueSailor"
    assert amazon.brand({"top": "Auto Accessories"}, "Seat gap filler") == "BLUEGEARS"


def test_required_reads_the_product_type_schema(monkeypatch):
    asked = []
    monkeypatch.setattr(amazon, "call", lambda m, path, params=None, json=None: asked.append((path, params)) or
                        {"schema": {"link": {"resource": "https://schema"}}})

    class Reply:
        def json(self):
            not_parent = {"not": {"required": ["parentage_level"]}}
            return {"required": ["item_name"], "allOf": [
                {"if": {"anyOf": [not_parent]}, "then": {"required": ["department"]}},
                {"if": {"not": {"required": ["exemption"]}}, "then": {"required": ["identifier"]}},
                {"if": {"required": ["dg"], "properties": {"dg": {"contains": {"properties": {"value": {"enum": ["ghs"]}}}}}},
                 "then": {"required": ["safety_sheet"]}},
                {"allOf": [{"if": not_parent, "then": {"required": ["pattern"]}},
                           {"if": {"required": ["parentage_level"]}, "then": {"required": ["variation_theme"]}}]}]}

    monkeypatch.setattr(amazon.httpx, "get", lambda url, timeout=60: Reply())
    listing = {"exemption": [{"value": True}], "dg": [{"value": "not_applicable"}]}
    assert amazon.required("PILLOW", listing) == ["item_name", "department", "pattern"]
    assert "identifier" in amazon.required("PILLOW", {})
    assert "safety_sheet" in amazon.required("PILLOW", {"dg": [{"value": "ghs"}]})
    assert asked[0][0].endswith("/productTypes/PILLOW") and asked[0][1]["requirements"] == "LISTING"


def test_variation_theme_uses_style_when_colour_is_shared():
    kids = [{"color": [{"value": "Bronze"}], "style": [{"value": s}]} for s in ("Bee", "Dragon")]
    assert amazon.variation_theme(kids) == "STYLE"
    assert amazon.variation_theme([{"color": [{"value": c}]} for c in ("Red", "Blue")]) == "COLOR"
