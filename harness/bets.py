import copy
from collections import Counter
from contextlib import contextmanager
from datetime import date, timedelta

from filelock import FileLock

from . import store
from .config import ROOT


def load():
    return sorted(store.read("bets").values(), key=lambda b: b["n"])


@contextmanager
def locked():
    # parallel batch workers on this laptop share the bets and runs/latest-cheap.json
    with FileLock(ROOT / ".lock"):
        yield


@contextmanager
def edit():
    with locked():
        items = load()
        before = {b["variant_id"]: b for b in copy.deepcopy(items)}
        yield items
        changes = {b["variant_id"]: _changed(before.get(b["variant_id"], {}), b) for b in items}
        store.merge("bets", {v: fields for v, fields in changes.items() if fields})


def _changed(old, new):
    return {k: v for k, v in new.items() if k not in old or old[k] != v}


def add(items, bet):
    if any(b["variant_id"] == bet["variant_id"] for b in items):
        return False
    items.append({"kind": "new", "state": "queued", "notes": "", "orders": 0, "cancels": 0, "visits": 0,
                  "history": [], "created": date.today().isoformat(), **bet, "n": len(items) + 1})
    return True


def update(items, variant_id, **fields):
    for b in items:
        if b["variant_id"] == variant_id:
            b.update(fields)
            return b


def find(items, text):
    text = text.strip()
    if text.isdigit():
        hits = [b for b in items if b["n"] == int(text) or text in (b["variant_id"], b.get("product_id"))]
        if hits:
            return hits
    words = text.lower().split()
    return [b for b in items if text == b.get("asin") or all(w in b.get("title", "").lower() for w in words)]


def summary(items, today=None):
    since = ((today or date.today()) - timedelta(days=30)).isoformat()
    orders = sum(1 for b in items for d in b.get("order_dates") or [] if d >= since)
    return {"bets": len(items), "by_state": dict(Counter(b["state"] for b in items)),
            "by_kind": dict(Counter(b["kind"] for b in items)),
            "live_by_claude_account": dict(Counter((b.get("claude_account") or {}).get("name", "not recorded") for b in items if b["state"] in ("live", "winning", "flagged"))),
            "by_category": Counter(b.get("category", "") for b in items).most_common(15),
            "orders_per_day_30d": round(orders / 30, 2), "goal_per_day": 100}
