import json
import re
from collections import Counter
from datetime import date
from math import ceil

from . import bets, nayaglobal, price, rules
from .config import ROOT

RUNS = ROOT / "runs"
MIN_PHOTOS = 3
NO_BRAND = {"", "other", "others", "other/other", "generic", "no", "none", "nothing", "-", "--", "n/a", "na", "null", "oem", "/"}


def supplier_brand(variant):
    brand = (variant.get("brand") or "").strip()
    return "" if brand.lower() in NO_BRAND else brand


def reject(variant):
    if rules.text_reject(supplier_brand(variant)) == "brand":
        return "brand"
    ok, reason = price.viable(variant)
    if not ok:
        return reason
    material = " ".join(map(str, (variant.get("attributes") or {}).get("Material") or []))
    reason = rules.text_reject(" ".join([variant["title"], *map(str, variant["options"].values()), material]))
    if reason:
        return reason
    if len({variant.get("image"), *(variant.get("images") or [])} - {"", None}) < MIN_PHOTOS:
        return "few photos"
    return None


def _alnum(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def brand_on_photos(brand, texts):
    """The supplier's brand read off the photos: such a product is dropped (R72)."""
    b = _alnum(brand or "")
    return len(b) >= 4 and any(b in _alnum(t) for t in texts)


def cheap(queries, target=5000, existing=None, per_query=None):
    taken = {b["variant_id"] for b in (bets.load() if existing is None else existing)}
    kept, dropped, seen = [], Counter(), set()
    for query in queries:
        page, more, stop = 1, True, min(target, len(kept) + (per_query or target))
        while more and len(kept) < stop:
            products, more = nayaglobal.search(query, page)
            page += 1
            for row in products:
                if len(kept) >= stop:
                    break
                if row["id"] in seen:
                    continue
                seen.add(row["id"])
                try:
                    found = nayaglobal.variants(row["id"])
                except nayaglobal.Gone:
                    continue
                for v in found:
                    reason = "already a bet" if v["id"] in taken else reject(v)
                    if reason:
                        dropped[reason] += 1
                    elif len(kept) < stop:
                        v["weight_doubt"] = v["weight_kg"] == 0.05
                        v["check_logo"] = supplier_brand(v)
                        kept.append(v)
    RUNS.mkdir(exist_ok=True)
    result = {"kept": kept, "dropped": dict(dropped)}
    (RUNS / f"{date.today()}-cheap.json").write_text(json.dumps(result, ensure_ascii=False))
    return result


TRIED = RUNS / "tried.json"


def next_batch(queries, size=50, existing=None, tried_path=None):
    path = tried_path or TRIED
    state = json.loads(path.read_text()) if path.exists() else {"products": [], "variants": {}, "pages": {}}
    done, tried = set(state["products"]), state["variants"]
    taken = {b["variant_id"] for b in (bets.load() if existing is None else existing)}
    kept = []
    for i, query in enumerate(queries):
        stop = len(kept) + ceil((size - len(kept)) / (len(queries) - i))  # each term gets its share
        while len(kept) < stop and state["pages"].get(query, 1):
            page = state["pages"].get(query, 1)
            products, more = nayaglobal.search(query, page)
            for row in products:
                if len(kept) >= stop:
                    break
                if row["id"] in done:
                    continue
                try:
                    found = nayaglobal.variants(row["id"])
                except nayaglobal.Gone:
                    found = []
                for v in found:
                    if v["id"] in tried:
                        continue
                    if len(kept) >= stop:
                        break
                    reason = "already a bet" if v["id"] in taken else reject(v)
                    if not reason and len(found) > 1 and not any(v["options"].values()):
                        reason = "no options"  # siblings can't be told apart
                    tried[v["id"]] = reason or "sent"
                    if not reason:
                        v["weight_doubt"] = v["weight_kg"] == 0.05
                        v["check_logo"] = supplier_brand(v)
                        v["term"] = query
                        kept.append(v)
                if all(v["id"] in tried for v in found):
                    done.add(row["id"])
            if all(r["id"] in done for r in products):
                state["pages"][query] = page + 1 if more else 0
    path.parent.mkdir(exist_ok=True)
    with bets.locked():  # merge with what parallel batches wrote meanwhile
        now = json.loads(path.read_text()) if path.exists() else {"products": [], "variants": {}, "pages": {}}
        state["products"] = sorted(done | set(now["products"]))
        state["variants"] = now["variants"] | tried
        state["pages"] = now["pages"] | state["pages"]
        path.write_text(json.dumps(state, indent=0))
    return kept
