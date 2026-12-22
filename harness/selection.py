import json
from datetime import date

from . import sqp
from .config import ROOT

FILE = ROOT / "rules/selection.json"


def settings():
    return json.loads(FILE.read_text())  # read on every call: edits apply without restarting the server


def _active(entry, today):
    return entry.get("from", "") <= today <= entry.get("until", "9999")


def _match(term, entry):
    t = term.lower()
    return next((x for x in entry["terms"] if x in t), None)


def plan():
    s, today = settings(), date.today().isoformat()
    return {"updated": s["updated"], "source": s["source"], "focus": [f for f in s["focus"] if _active(f, today)],
            "later": [f for f in s["focus"] if f.get("from", "") > today], "avoid": s["avoid"], "lessons": s.get("lessons", []),
            "limits": {k: s[k] for k in ("max_fast_share", "min_orders_for_fast_share", "price_vs_paid")}}


def check(term):
    """Facts and verdict for a search term: skip it when selection.json avoids it or most buyers want fast delivery."""
    s, today = settings(), date.today().isoformat()
    f = sqp.facts(term)
    out = {"sqp": f, "focus": next((x["kind"] for x in s["focus"] if _active(x, today) and _match(term, x)), None), "skip": None}
    if a := next((x for x in s["avoid"] if _match(term, x)), None):
        out["skip"] = f"avoid list: {a['kind']} ({a['why']})"
    elif f and f["fast_share"] is not None and f["market_orders"] >= s["min_orders_for_fast_share"] and f["fast_share"] > s["max_fast_share"]:
        out["skip"] = f"{f['fast_share']:.0%} of {f['market_orders']} orders were delivered within 2 days"
    return out


def dearer(asp, term_check):
    """A note when our price is well above what shoppers paid on the term, else None."""
    paid = ((term_check or {}).get("sqp") or {}).get("paid_median")
    limit = settings()["price_vs_paid"]
    if paid and asp and asp > paid * limit:
        return f"ASP {asp} is over {limit}x the Rs {paid:g} shoppers paid"
    return None
