import json
from datetime import date

from .config import ROOT

PATH = ROOT / "bets.json"


def load(path=None):
    try:
        return json.loads(open(path or PATH).read())
    except FileNotFoundError:
        return []


def save(items, path=None):
    open(path or PATH, "w").write(json.dumps(items, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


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
