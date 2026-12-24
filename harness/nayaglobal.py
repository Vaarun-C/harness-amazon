import re
import time

import httpx

from .config import env

URL = "https://api.nayaglobalshop.com/v1"


# answers of the import that trying again won't change; anything else may pass
FINAL = {"VALIDATION_ERROR", "RESTRICTED", "NOT_MATCHED", "VARIANTS_NOT_MATCHED", "NEEDS_CHECKING", "AUTH_FAILED", "FORBIDDEN"}


class Gone(Exception):
    pass


class Refused(RuntimeError):
    def __init__(self, path, error):
        super().__init__(f"Nayaglobal {path}: {error}")
        self.error = error

UNCHECKED = "/products/unchecked"  # the one path that takes no destination


def call(path, body, timeout=60):
    for wait in (5, 15, 30, 60, 120, 240):
        reply = httpx.post(URL + path, json=body if path == UNCHECKED else {"destination": {"country": "IN"}, **body},
                           headers={"Authorization": "Bearer " + env("NAYAGLOBAL_API_KEY")}, timeout=timeout)
        if reply.status_code == 404:
            raise Gone(body)
        data = reply.json()
        if (data.get("error") or {}).get("code") != "RATE_LIMITED":
            break
        time.sleep(wait)
    if not data.get("success"):
        raise Refused(path, data.get("error"))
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


def words(title):
    return tuple(re.findall(r"\w+", title[:140].lower()))  # Nayaglobal cuts titles at 140 characters


def _import_call(path, body, **kw):
    try:
        return call(path, body, **kw)
    except Gone:
        raise RuntimeError(f"Nayaglobal answered 'not found' to {path}: its import endpoint isn't live, or the product is in a category it has switched off") from None


def add(listing):
    # a new CJ product with its finished listing, no price: Nayaglobal works that out. Sending it again carries on where it
    # stopped, and until it finishes buyers may see the supplier's own photos, so a failure that can pass is tried again
    for wait in (5, 30, 60, None):
        try:
            return _import_call("/products/import", {"listing": listing}, timeout=300)
        except Refused as e:
            problem = e
            if (e.error or {}).get("code") in FINAL:
                raise
        except (httpx.TransportError, ValueError) as e:  # ValueError: a server error page instead of JSON
            problem = e
        if wait:
            time.sleep(wait)
    raise Refused("/products/import", {"code": "NOT_FINISHED", "message": f"push it again later, or tell Varun: buyers may "
                                       f"see the supplier's own listing until it finishes. Last problem: {problem}"})


def unchecked():
    # titles of CJ products someone put on Nayaglobal without a checked listing
    titles, body = set(), {"page_size": 100}
    while True:
        page = _import_call(UNCHECKED, body)
        titles |= {words(p["title"]) for p in page["products"]}
        if not page["next"]:
            return titles
        body["after"] = page["next"]


def still_there(product_id, variant_id):
    return current(product_id, variant_id) is not None
