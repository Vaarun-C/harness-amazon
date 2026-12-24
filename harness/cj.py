import re
import time
from functools import cache

import httpx

from .config import env
from .nayaglobal import Gone

NAME = "CJ Dropshipping"
URL = "https://developers.cjdropshipping.com/api2.0/v1"
GONE = {1602000, 1602001, 1602002, 1602003}  # not found, or taken off the shelves
TOO_FAST = 1600200


@cache
def _token():
    reply = httpx.post(URL + "/authentication/getAccessToken", json={"apiKey": env("CJ_API_KEY")}, timeout=60).json()
    if not reply.get("result"):
        raise RuntimeError(f"CJ sign-in: {reply.get('code')} {reply.get('message')}")
    return reply["data"]["accessToken"]


def call(path, params):
    for wait in (5, 15, 30, 60):
        time.sleep(1.1)  # a free CJ account may ask once a second
        reply = httpx.get(URL + path, params=params, headers={"CJ-Access-Token": _token()}, timeout=60).json()
        if reply.get("code") != TOO_FAST:
            break
        time.sleep(wait)
    if reply.get("code") in GONE:
        raise Gone(params)
    if not reply.get("result"):
        raise RuntimeError(f"CJ {path}: {reply.get('code')} {reply.get('message')}")
    return reply["data"]


def search(query, page):
    data = call("/product/listV2", {"keyWord": query, "page": page, "size": 50})
    rows = [p for c in data.get("content") or [] for p in c.get("productList") or []]
    return [{"id": p["id"], "title": p["nameEn"]} for p in rows], page < data["totalPages"]


def _options(names, values):
    # "Color-Size" with "Black-XXL"; a value with its own dash can't be split safely, so it stays whole
    names, parts = (names or "").split("-"), (values or "").split("-")
    return dict(zip(names, parts)) if all(names) and len(names) == len(parts) else {"Option": values or ""}


def variants(product_id):
    p = call("/product/query", {"pid": product_id})
    if str(p["status"]) != "3":  # 3 = on sale
        raise Gone(product_id)
    shared = {"product_id": p["pid"], "title": p["productNameEn"], "category": {"top": re.split(r"\s*>\s*|\s+/\s+", p.get("categoryName") or "")[0]},
              "images": p.get("productImageSet") or [p["bigImage"]], "brand": None, "description": p.get("description") or "",
              "bullet_points": [], "attributes": {"Material": p.get("materialNameEnSet") or []}}
    return [{"id": v["vid"], "options": _options(p.get("productKeyEn"), v.get("variantKey")), "image": v.get("variantImage"),
             "price": {"amount": float(v["variantSellPrice"])}, "weight_kg": float(v.get("variantWeight") or 0) / 1000,
             "dimensions": {k: float(v.get("variant" + k.title()) or 0) / 10 for k in ("length", "width", "height")}, **shared}
            for v in p["variants"]]


def current(product_id, variant_id):
    # today's price, or None when it's off sale or out of stock in China
    try:
        v = call("/product/variant/queryByVid", {"vid": variant_id, "features": "enable_inventory"})
    except Gone:
        return None
    stock = sum(i["totalInventory"] for i in v["inventories"] if i["countryCode"] == "CN")
    return {"id": v["vid"], "price": {"amount": float(v["variantSellPrice"])}} if stock else None
