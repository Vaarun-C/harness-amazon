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
        mine = [o for o in orders if o["sku"] == sku(bet) and o["date"] >= bet["live_on"]]
        statuses.update({o["order_id"]: o["status"] for o in mine})
        dates = bet.setdefault("order_day", {})
        dates.update({o["order_id"]: o["date"] for o in mine})
        bet["order_dates"] = sorted(dates[i] for i, s in statuses.items() if s != "Canceled")
        bet["cancels"] = sum(s == "Canceled" for s in statuses.values())
        bet["orders"] = len(statuses) - bet["cancels"]
        bet["visits"] = traffic.get(bet.get("asin"), bet["visits"])
        new = state(bet, today)
        if new != bet["state"]:
            changed.append(bet)
        bet["state"] = new
        bet["history"].append({"date": today.isoformat(), "state": new, "orders": bet["orders"],
                               "cancels": bet["cancels"], "visits": bet["visits"]})
    return changed
