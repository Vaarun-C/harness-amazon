import csv
from functools import cache

from .config import ROOT

STATS = ROOT / "statistics"


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


@cache
def _rows(stamp):
    rows = []
    for f in sorted(STATS.glob("*.csv")):
        with f.open(encoding="utf-8-sig") as fh:
            next(fh)  # Brand=[...] line above the header
            rows += list(csv.DictReader(fh))
    return rows


def rows():
    stamp = tuple((f.name, f.stat().st_mtime) for f in sorted(STATS.glob("*.csv")))  # new reports dropped in are read at once
    return _rows(stamp)


def facts(term):
    """Amazon's Search Query Performance figures for a term: exact match, else every reported search holding all its words."""
    words = term.lower().split()
    hits = [r for r in rows() if r["Search Query"] == term.lower()] or [r for r in rows() if all(w in r["Search Query"].split() for w in words)]
    if not hits:
        return None
    total = lambda col: sum(_num(r[col]) for r in hits)
    orders = total("Purchases: Total Count")
    fast = sum(total(f"Purchases: {s} Shipping Speed") for s in ("Same-Day", "1D", "2D"))
    paid = sorted(_num(r["Purchases: Price (Median)"]) for r in hits if _num(r["Purchases: Price (Median)"]))
    latest = max(r["Reporting Date"] for r in hits)
    return {"matched": sorted({r["Search Query"] for r in hits})[:5] + (["..."] if len({r["Search Query"] for r in hits}) > 5 else []),
            "searches_latest_month": int(sum(_num(r["Search Query Volume"]) for r in hits if r["Reporting Date"] == latest)),
            "market_orders": int(orders), "fast_share": round(fast / orders, 2) if orders else None,
            "paid_median": paid[len(paid) // 2] if paid else None,
            "ours": {k: int(total(f"{k.title().replace('Carts', 'Cart Adds').replace('Shown', 'Impressions')}: Brand Count"))
                     for k in ("shown", "clicks", "carts", "purchases")}}
