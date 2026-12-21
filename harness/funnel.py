import json
from collections import Counter
from datetime import date

from . import bets, nayaglobal, price, rules
from .config import ROOT

RUNS = ROOT / "runs"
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
    return rules.text_reject(variant["title"] + " " + " ".join(map(str, variant["options"].values())))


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
