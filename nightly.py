import json
from datetime import date, timedelta

from harness import amazon, bets, judge, usage
from harness.config import ROOT

TRACKER = ROOT / "tracker"


def row(bet, today):
    live, cost = bet.get("live_on"), bet.get("cost") or {}
    return {"bet": bet["n"], "title": bet.get("listed_title") or bet.get("title", ""), "kind": bet["kind"],
            "category": bet.get("category", ""), "state": bet["state"], "asp": bet.get("asp"), "live_on": live,
            "days_live": (today - date.fromisoformat(live)).days if live else None, "visits": bet["visits"],
            "orders": bet["orders"], "cancels": bet["cancels"], "asin": bet.get("asin"), "notes": bet.get("notes", ""),
            "order_dates": bet.get("order_dates", []), "updated": today.isoformat(), "checks": "; ".join(bet.get("checks", [])),
            "kg": bet.get("kg"), "nayaglobal_kg": bet.get("supplier_kg"), "nayaglobal_asp": bet.get("supplier_asp"),
            "claude_account": (bet.get("claude_account") or {}).get("name", ""),  # the name only: guests read the tracker
            "claude_tokens": cost.get("claude_tokens"), "claude_usd": cost.get("claude_usd"), "modal_usd": cost.get("modal_usd"),
            **{f"{k}_tokens": (cost.get("fields") or {}).get(k) for k in (*usage.FIELDS, "attributes")}}


def run(today=None):
    today = today or date.today()
    # slow Amazon calls first, then reload and save under the lock so parallel batch writes aren't lost
    orders = amazon.orders_since((today - timedelta(days=60)).isoformat())
    traffic = amazon.traffic((today - timedelta(days=30)).isoformat(), today.isoformat())
    asins = {}
    for bet in bets.load():
        if bet["state"] in judge.JUDGED and not bet.get("asin"):
            found = amazon.listing(judge.sku(bet)) or {}
            asins[bet["variant_id"]] = ((found.get("summaries") or [{}])[0]).get("asin")
    with bets.edit() as items:
        for bet in items:
            if not bet.get("asin") and asins.get(bet["variant_id"]):
                bet["asin"] = asins[bet["variant_id"]]
        judge.apply(items, orders, traffic, today)
    TRACKER.mkdir(exist_ok=True)
    rows = [row(b, today) for b in items]
    (TRACKER / "bets.json").write_text(json.dumps({"rows": rows}, ensure_ascii=False))
    cell = lambda v: json.dumps(v) if isinstance(v, list) else "" if v is None else v
    sheet = [list(rows[0])] + [[cell(v) for v in r.values()] for r in rows] if rows else []
    (TRACKER / "sheet.json").write_text(json.dumps(sheet, ensure_ascii=False))
    return {"winners": [b for b in items if b["state"] == "winning"], "flagged": [b for b in items if b["state"] == "flagged"]}


if __name__ == "__main__":
    result = run()
    print(json.dumps({k: [b["n"] for b in v] for k, v in result.items()}))
