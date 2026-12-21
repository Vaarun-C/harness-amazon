import fcntl
import json
from collections import Counter
from contextlib import contextmanager
from datetime import date, timedelta

from .config import ROOT

PATH = ROOT / "bets.json"


def load(path=None):
    try:
        return json.loads(open(path or PATH).read())
    except FileNotFoundError:
        return []


def save(items, path=None):
    open(path or PATH, "w").write(json.dumps(items, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


@contextmanager
def locked():
    # parallel batch workers share bets.json, runs/tried.json and runs/latest-cheap.json
    with open(ROOT / ".lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


@contextmanager
def edit(path=None):
    with locked():
        items = load(path)
        yield items
        save(items, path)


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
            "by_category": Counter(b.get("category", "") for b in items).most_common(15),
            "orders_per_day_30d": round(orders / 30, 2), "goal_per_day": 100}
