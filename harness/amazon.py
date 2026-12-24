import gzip
import json
import re
import time
from urllib.parse import quote

import httpx
from jsonschema import Draft202012Validator

from .config import env

IN = "A21TJRUUN4KGV"
HOST = "https://sellingpartnerapi-eu.amazon.com"
_token = {"value": None, "expires": 0}

PETS = re.compile(r"\b(pets?|dogs?|cats?|puppy|puppies|kittens?|birds?|parrots?|fish|aquarium|hamsters?|rabbits?)\b", re.I)
VEHICLES = re.compile(r"\b(cars?|bikes?|motorcycles?|motorbikes?|scooters?|vehicles?|automobiles?|automotive|auto accessor\w*)\b", re.I)


def call(method, path, params=None, json=None):
    if time.time() > _token["expires"]:
        reply = httpx.post("https://api.amazon.com/auth/o2/token", timeout=30, data={
            "grant_type": "refresh_token", "refresh_token": env("ESHWAR_REFRESH_TOKEN"),
            "client_id": env("ESHWAR_CLIENT_ID"), "client_secret": env("ESHWAR_CLIENT_SECRET")})
        reply.raise_for_status()
        _token.update(value=reply.json()["access_token"], expires=time.time() + 3000)
    url = HOST + path.format(seller=env("ESHWAR_SELLER_ID"))
    for attempt in range(6):
        try:
            reply = httpx.request(method, url, params={"marketplaceIds": IN, **(params or {})}, json=json, timeout=60,
                                  headers={"x-amz-access-token": _token["value"]})
        except httpx.TransportError:  # connection resets happen behind the cloud proxy
            if attempt == 5:
                raise
            time.sleep(2 ** attempt)
            continue
        if reply.status_code != 429:
            break
        time.sleep(2 ** attempt)
    if reply.status_code == 404 and method == "GET":
        return None
    if reply.status_code >= 400:
        raise RuntimeError(f"Amazon {method} {path}: {reply.status_code} {reply.text[:1000]}")
    return reply.json()


def brand(category, title):
    text = f"{(category or {}).get('top', '')} {(category or {}).get('second', '')} {title}"
    if PETS.search(text):
        return "BLUETAILS"
    if VEHICLES.search(text):
        return "BLUEGEARS"
    return "BlueSailor"


def product_type(keywords):
    found = call("GET", "/definitions/2020-09-01/productTypes", {"keywords": keywords})["productTypes"]
    return found[0]["name"] if found else "HOME"


def required(ptype, listing):
    found = call("GET", f"/definitions/2020-09-01/productTypes/{ptype}", {"requirements": "LISTING", "locale": "en_IN"})
    return _required(httpx.get(found["schema"]["link"]["resource"], timeout=60).json(), listing)


def _required(schema, listing):
    # top-level fields, plus each "if ... then required" whose condition holds for our listing
    out = list(schema.get("required", []))
    for rule in schema.get("allOf", []):
        if "if" in rule and Draft202012Validator(rule["if"]).is_valid(listing):
            out += rule["then"].get("required", [])
        out += _required({"allOf": rule.get("allOf", [])}, listing)
    return list(dict.fromkeys(out))


def _path(sku):
    return "/listings/2021-08-01/items/{seller}/" + quote(sku, safe="")


def put_listing(sku, ptype, attributes, preview=False, requirements="LISTING"):
    params = {"includedData": "issues", **({"mode": "VALIDATION_PREVIEW"} if preview else {})}
    reply = call("PUT", _path(sku), params, {"productType": ptype, "requirements": requirements, "attributes": attributes})
    return {"status": reply.get("status"), "issues": reply.get("issues") or []}


def errors(reply):
    return [i for i in reply["issues"] if i.get("severity") == "ERROR"]


def listing(sku):
    return call("GET", _path(sku), {"includedData": "summaries,attributes,issues,offers,fulfillmentAvailability"})


def patch_listing(sku, ptype, patches, preview=False):
    params = {"includedData": "issues", **({"mode": "VALIDATION_PREVIEW"} if preview else {})}
    reply = call("PATCH", _path(sku), params, {"productType": ptype, "patches": patches})
    return {"status": reply.get("status"), "issues": reply.get("issues") or []}


def _value(v):
    return [{"value": v, "marketplace_id": IN}]


def _text(v):
    return [{"value": v, "marketplace_id": IN, "language_tag": "en_IN"}]


def mrp(asp):
    return round(asp * 1.2)


def offer_attributes(asp):
    price = lambda value: [{"schedule": [{"value_with_tax": value}]}]
    return {"purchasable_offer": [{"marketplace_id": IN, "currency": "INR", "our_price": price(asp), "maximum_retail_price": price(mrp(asp))}],
            "fulfillment_availability": [{"fulfillment_channel_code": "DEFAULT", "quantity": 1, "lead_time_to_ship_max_days": 21}]}


def listing_attributes(sku, draft, brand_name, asp, image_urls):
    a = {
        "item_name": _text(draft["title"]),
        "bullet_point": [t for b in draft["bullets"] for t in _text(b)],
        "product_description": _text(draft["description"]),
        "generic_keyword": _text(draft["keywords"]),
        "brand": _text(brand_name),
        "manufacturer": _text(brand_name),
        "supplier_declared_has_product_identifier_exemption": _value(True),
        "model_number": _value(sku),
        "part_number": _value(sku),
        "supplier_declared_dg_hz_regulation": _value("not_applicable"),
        "number_of_items": _value(1),
        "unit_count": [{"value": 1.0, "type": {"value": "count", "language_tag": "en_IN"}, "marketplace_id": IN}],
        "item_weight": [{"value": draft["weight_g"], "unit": "grams", "marketplace_id": IN}],
        "item_type_name": _text("Not Applicable"),
        "country_of_origin": _value("CN"),
        "importer_contact_information": _text("Globali,Delhi"),
        "packer_contact_information": _text("Globali,Delhi"),
        "rtip_manufacturer_contact_information": _text("Nayaglobal"),
        "condition_type": _value("new_new"),
        "warranty_description": _text("No warranty"),
        "external_product_information": [{"entity": "HSN Code", "value": draft["hsn"], "marketplace_id": IN}],
        "main_product_image_locator": [{"media_location": image_urls[0], "marketplace_id": IN}],
        **{f"other_product_image_locator_{i}": [{"media_location": u, "marketplace_id": IN}] for i, u in enumerate(image_urls[1:9], 1)},
        **offer_attributes(asp),
    }
    for name, values in (draft.get("extra") or {}).items():
        a[name] = [{**v, "marketplace_id": IN} for v in values]
    return a


def orders_since(after):
    found, token = [], None
    while True:
        params = {"MarketplaceIds": IN, **({"NextToken": token} if token else {"CreatedAfter": after})}
        page = call("GET", "/orders/v0/orders", params)["payload"]
        for order in page.get("Orders", []):
            items = call("GET", f"/orders/v0/orders/{order['AmazonOrderId']}/orderItems")["payload"]["OrderItems"]
            for item in items:
                found.append({"sku": item["SellerSKU"], "order_id": order["AmazonOrderId"], "status": order["OrderStatus"],
                              "date": order["PurchaseDate"][:10], "units": item.get("QuantityOrdered", 0)})
            time.sleep(2)
        token = page.get("NextToken")
        if not token:
            return found


def _report(report_type, options, start, end):
    made = call("POST", "/reports/2021-06-30/reports", json={"reportType": report_type, "marketplaceIds": [IN],
                                                              "dataStartTime": start, "dataEndTime": end, "reportOptions": options})
    while True:
        report = call("GET", f"/reports/2021-06-30/reports/{made['reportId']}")
        if report["processingStatus"] == "DONE":
            break
        if report["processingStatus"] in ("CANCELLED", "FATAL"):
            raise RuntimeError(f"report {report_type}: {report['processingStatus']}")
        time.sleep(30)
    doc = call("GET", f"/reports/2021-06-30/documents/{report['reportDocumentId']}")
    raw = httpx.get(doc["url"], timeout=120).content
    return json.loads(gzip.decompress(raw) if doc.get("compressionAlgorithm") == "GZIP" else raw)


def traffic(start, end):
    data = _report("GET_SALES_AND_TRAFFIC_REPORT", {"dateGranularity": "DAY", "asinGranularity": "CHILD"}, start, end)
    return {r["childAsin"]: (r.get("trafficByAsin") or {}).get("sessions", 0) for r in data.get("salesAndTrafficByAsin", [])}


def skus_for(asins):
    found = {}
    for i in range(0, len(asins), 20):
        reply = call("GET", "/listings/2021-08-01/items/{seller}", {"identifiers": ",".join(asins[i:i + 20]),
                                                                    "identifiersType": "ASIN", "includedData": "summaries"})
        for item in reply.get("items", []):
            for summary in item.get("summaries", []):
                found[summary["asin"]] = item["sku"]
    return found


# a parent carries the product's text and images but no offer; what makes one variant itself stays on the children
CHILD_ONLY = {"purchasable_offer", "fulfillment_availability", "color", "size", "model_number", "part_number",
              "parentage_level", "child_parent_sku_relationship", "variation_theme", "merchant_suggested_asin",
              "externally_assigned_product_identifier", "list_price", "item_weight", "style"}


def variation_theme(children):
    # style: a design (bookmark shapes) when colour and size are all the same
    differ = [k for k in ("color", "size", "style") if len({json.dumps(c.get(k, [{}])[0].get("value")) for c in children}) > 1]
    return "/".join(k.upper() for k in differ) or None


def parent_attributes(child, title, theme):
    a = {k: v for k, v in child.items() if k not in CHILD_ONLY}
    a["item_name"] = _text(title)
    a.setdefault("batteries_required", _value(False))  # nothing with batteries is sold (rules)
    a["parentage_level"] = _value("parent")
    a["variation_theme"] = [{"name": theme, "marketplace_id": IN}]
    return a


def child_patches(parent_sku, theme):
    return [{"op": "replace", "path": "/attributes/parentage_level", "value": _value("child")},
            {"op": "replace", "path": "/attributes/child_parent_sku_relationship",
             "value": [{"child_relationship_type": "variation", "parent_sku": parent_sku, "marketplace_id": IN}]},
            {"op": "replace", "path": "/attributes/variation_theme", "value": [{"name": theme, "marketplace_id": IN}]}]
