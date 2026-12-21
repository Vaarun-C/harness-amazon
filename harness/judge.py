from datetime import date

JUDGED = {"live", "waiting", "winning", "flagged"}


def sku(bet):
    return bet.get("sku") or bet["variant_id"]


def state(bet, today):
    if bet["orders"] > 0:
        return "winning"
    if (today - date.fromisoformat(bet["live_on"])).days >= 30:
        return "flagged"
    return "waiting"


def apply(items, orders, traffic, today):
    changed = []
    for bet in items:
        if bet["state"] not in JUDGED:
            continue
        statuses = bet.setdefault("order_status", {})
        statuses.update({o["order_id"]: o["status"] for o in orders if o["sku"] == sku(bet)})
        bet["cancels"] = sum(s == "Canceled" for s in statuses.values())
        bet["orders"] = len(statuses) - bet["cancels"]
        bet["visits"] = traffic.get(sku(bet), bet["visits"])
        new = state(bet, today)
        if new != bet["state"]:
            changed.append(bet)
        bet["state"] = new
        bet["history"].append({"date": today.isoformat(), "state": new, "orders": bet["orders"],
                               "cancels": bet["cancels"], "visits": bet["visits"]})
    return changed
