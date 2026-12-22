import json
import re
from datetime import date
from functools import cache

import httpx

from .config import ROOT

FX_URL = "https://api.frankfurter.dev/v1/latest?base=USD&symbols=CNY"  # central-bank reference rates, no key
FX_SAVED = ROOT / "runs/fx.json"
MAX_ASP = 3000
MAX_KG = 2
SIZE = re.compile(r"(\d+(?:\.\d+)?)\s*[*x×]\s*(\d+(?:\.\d+)?)\s*[*x×]\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", re.I)


def chargeable_kg(weight_kg, dims):
    sides = [(dims or {}).get(k) for k in ("length", "width", "height")]
    volumetric = sides[0] * sides[1] * sides[2] / 5000 if all(sides) else 0
    return max(weight_kg or 0, volumetric)


def option_dims(options):
    for value in (options or {}).values():
        m = SIZE.search(str(value))
        if m:
            scale = 10 if (m[4] or "").lower() == "mm" else 1
            return dict(zip(("length", "width", "height"), (float(x) / scale for x in m.groups()[:3])))
    return None


@cache
def _usd_to_rmb(day):
    try:
        reply = httpx.get(FX_URL, timeout=15, follow_redirects=True)
        reply.raise_for_status()
        saved = {"rate": reply.json()["rates"]["CNY"], "date": reply.json()["date"]}
        FX_SAVED.write_text(json.dumps(saved))
    except (httpx.HTTPError, KeyError, ValueError):
        saved = json.loads(FX_SAVED.read_text())  # the last rate fetched, committed with bets.json
    return saved["rate"]


def usd_to_rmb():
    return _usd_to_rmb(date.today())


def asp(usd, kg):
    sv = (21.87 * usd * usd_to_rmb() + 1698 * kg + 97) * 1.2441
    margin = 100 if sv < 500 else 70
    return round((sv + margin) * 1.25)


def viable(variant):
    # sizes written in the options (e.g. "55*15*28") catch supplier weights that are far too low
    kg = max(chargeable_kg(variant.get("weight_kg"), variant.get("dimensions")), chargeable_kg(0, option_dims(variant.get("options"))))
    variant["kg"] = round(kg, 3)
    if not variant["kg"]:
        return False, "no weight"
    variant["asp"] = asp(variant["price"]["amount"], variant["kg"])
    if variant["asp"] >= MAX_ASP:
        return False, "asp>=3000"
    if variant["kg"] >= MAX_KG:
        return False, "kg>=2"
    return True, ""
