import json
import re
from collections import Counter
from datetime import date
from math import ceil

from filelock import FileLock

from . import bets, cj, claims, nayaglobal, price, rules, store
from .config import ROOT

RUNS = ROOT / "runs"
PICKING = ROOT / ".picking"  # sessions on one laptop share its claims, so they pick one after the other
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


WATERMARKS = ("小红书", "抖音", "淘宝", "xiaohongshu", "rednote", "douyin", "taobao")


def brand_on_photos(brand, texts):
    """The supplier's brand, or a shop's social-app watermark, read off the photos: such a product is dropped (R72)."""
    b = _alnum(brand or "")
    return any((len(b) >= 4 and _near(b, _alnum(t))) or any(w in t.lower() for w in WATERMARKS) for t in texts)


def _near(brand, text):
    # OCR misreads a letter or two ("DaDaGon" for DADAGOU): any window of the text within 1 edit per 4 letters
    if brand in text:
        return True
    n, slack = len(brand), len(brand) // 4
    return n >= 6 and any(_edits(brand, text[i:i + n]) <= slack for i in range(max(1, len(text) - n + 1)))


def _edits(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def shared_photos(variants):
    """Ids of variants whose photos are all shared with a variant of another colour: they may not show this one."""
    key = lambda v: tuple(sorted(p.split("/")[-1] for p in v["photos"]))
    sizes = {"xs", "s", "m", "l", "xl", "xxl", "xxxl", "2xl", "3xl", "4xl", "5xl"}
    is_size = lambda k, x: "size" in k.lower() or any(c.isdigit() for c in str(x)) or str(x).strip().lower() in sizes
    o = lambda v: v["options"] if isinstance(v.get("options"), dict) else {"Color": v.get("options")}
    colour = lambda v: tuple(sorted(str(x) for k, x in o(v).items() if not is_size(k, x)))
    seen = {}
    for v in variants:
        seen.setdefault(key(v), set()).add(colour(v))
    return {v["id"] for v in variants if len(seen[key(v)]) > 1}


def search(query, page, platform):
    return cj.search(query, page) if platform == "cj" else nayaglobal.search(query, page, platform)


def _variants(row, platform, unchecked):
    if platform != "cj":
        return nayaglobal.variants(row["id"])
    if nayaglobal.words(row["title"]) in unchecked:
        return []
    return [v | {"on_nayaglobal": False} for v in cj.variants(row["id"])]


def cheap(queries, target=5000, existing=None, per_query=None, platform=None):
    taken = {b["variant_id"] for b in (bets.load() if existing is None else existing)}
    kept, dropped, seen = [], Counter(), set()
    unchecked = nayaglobal.unchecked() if platform == "cj" else set()
    for query in queries:
        page, more, stop = 1, True, min(target, len(kept) + (per_query or target))
        while more and len(kept) < stop:
            products, more = search(query, page, platform)
            page += 1
            for row in products:
                if len(kept) >= stop:
                    break
                if row["id"] in seen:
                    continue
                seen.add(row["id"])
                try:
                    found = _variants(row, platform, unchecked)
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


def _tried():
    return {"products": {}, "variants": {}, "pages": {}} | store.read("tried")


def next_batch(*args, **kwargs):
    with FileLock(PICKING):
        return _next_batch(*args, **kwargs)


def _next_batch(queries, size=50, existing=None, platform=None):
    state = _tried()
    done, tried = set(state["products"]), state["variants"]
    taken = {b["variant_id"] for b in (bets.load() if existing is None else existing)}
    page_key = lambda q: f"cj: {q}" if platform == "cj" else q  # CJ's own search has its own pages
    unchecked = nayaglobal.unchecked() if platform == "cj" else set()
    kept, pages = [], {}
    for i, query in enumerate(queries):
        stop = len(kept) + ceil((size - len(kept)) / (len(queries) - i))  # each term gets its share
        page, held = state["pages"].get(page_key(query), 1), set()
        while len(kept) < stop and page:
            products, more = search(query, page, platform)
            for row in products:
                if len(kept) >= stop:
                    break
                if row["id"] in done:
                    continue
                if not claims.claim([row["id"]])["mine"]:
                    held.add(row["id"])
                    continue
                try:
                    found = _variants(row, platform, unchecked)
                except nayaglobal.Gone:
                    found = []
                kept += _take(found, tried, taken, query, stop - len(kept))
                if all(v["id"] in tried for v in found):
                    done.add(row["id"])
            if any(r["id"] not in done | held for r in products):
                break
            page = page + 1 if more else 0
            if not held:  # what others hold may free up, so a later batch looks at that page again
                pages[page_key(query)] = page
    store.merge("tried", {"products": dict.fromkeys(done, 1), "variants": tried, "pages": pages})
    return kept


def _take(found, tried, taken, term, room):
    kept = []
    for v in found:
        if v["id"] in tried:
            continue
        if len(kept) >= room:
            break
        reason = "already a bet" if v["id"] in taken else reject(v)
        if not reason and len(found) > 1 and not any(v["options"].values()):
            reason = "no options"  # siblings can't be told apart
        tried[v["id"]] = reason or "sent"
        if not reason:
            v["weight_doubt"] = v["weight_kg"] == 0.05
            v["check_logo"] = supplier_brand(v)
            v["term"] = term
            kept.append(v)
    return kept


def siblings(product_ids, size=50):
    with FileLock(PICKING):
        return _siblings(product_ids, size)


def _siblings(product_ids, size):
    # untried variants of products we already bet on: their photos are mostly built already
    state = _tried()
    tried, taken, kept = state["variants"], {b["variant_id"] for b in bets.load()}, []
    for pid in product_ids:
        if len(kept) >= size:
            break
        if not claims.claim([pid])["mine"]:
            continue
        try:
            found = nayaglobal.variants(pid)
        except nayaglobal.Gone:
            continue
        kept += _take(found, tried, taken, f"siblings of {pid}", size - len(kept))
    store.merge("tried", {"variants": tried})
    return kept
