import time

import httpx

from .config import env

URL = "https://api.nayaglobalshop.com/v1"


class Gone(Exception):
    pass


def call(path, body):
    for wait in (5, 15, 30, 60, 120, 240):
        reply = httpx.post(URL + path, json={"destination": {"country": "IN"}, **body},
                           headers={"Authorization": "Bearer " + env("NAYAGLOBAL_API_KEY")}, timeout=60)
        if reply.status_code == 404:
            raise Gone(body)
        data = reply.json()
        if (data.get("error") or {}).get("code") != "RATE_LIMITED":
            break
        time.sleep(wait)
    if not data.get("success"):
        raise RuntimeError(f"Nayaglobal {path}: {data.get('error')}")
    return data["data"]


def search(query, page, platform=None):
    # platform: "cj" or "1688", None for both
    data = call("/products/list", {"query": query, "page": page, "page_size": 50} | ({"platform_code": platform} if platform else {}))
    return data["products"], data["page"]["has_more"]


def product(product_id):
    return call("/products/detail", {"product_id": product_id})["product"]


def variants(product_id):
    p = product(product_id)
    shared = {"product_id": p["id"], "title": p["title"], "category": p.get("category") or {},
              "images": p.get("images") or [], "brand": p.get("brand"), "description": p.get("description", ""),
              "bullet_points": p.get("bullet_points") or [], "attributes": p.get("attributes") or {}}
    return [{**v, **shared} for v in p["variants"]]


def current(product_id, variant_id):
    try:
        return next((v for v in product(product_id)["variants"] if v["id"] == variant_id), None)
    except Gone:
        return None


def still_there(product_id, variant_id):
    return current(product_id, variant_id) is not None
