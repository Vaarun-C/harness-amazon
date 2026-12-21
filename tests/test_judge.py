from datetime import date

from harness import judge

TODAY = date(2027, 1, 31)


def bet(live_on="2027-01-20", state="live", **more):
    return {"n": 1, "variant_id": "V1", "state": state, "live_on": live_on, "orders": 0, "cancels": 0, "visits": 0,
            "history": [], **more}


def order(status="Shipped", oid="O1"):
    return {"sku": "V1", "order_id": oid, "status": status, "date": "2027-01-25", "units": 1}


def test_waiting_before_30_days():
    items = [bet()]
    judge.apply(items, [], {}, TODAY)
    assert items[0]["state"] == "waiting"


def test_flagged_after_30_days_without_orders():
    items = [bet(live_on="2026-12-31", asin="B0V1")]
    judge.apply(items, [], {"B0V1": 40, "V1": 99}, TODAY)
    assert items[0]["state"] == "flagged" and items[0]["visits"] == 40


def test_winning_on_good_order():
    items = [bet()]
    changed = judge.apply(items, [order()], {}, TODAY)
    assert items[0]["state"] == "winning" and items[0]["orders"] == 1
    assert changed == items
    assert items[0]["history"][-1] == {"date": "2027-01-31", "state": "winning", "orders": 1, "cancels": 0, "visits": 0}


def test_cancelled_order_doesnt_count():
    items = [bet()]
    judge.apply(items, [order("Canceled")], {}, TODAY)
    assert items[0]["state"] == "waiting" and items[0]["cancels"] == 1 and items[0]["orders"] == 0


def test_winning_reverts_when_order_cancelled_later():
    items = [bet(live_on="2026-12-01")]
    judge.apply(items, [order()], {}, TODAY)
    judge.apply(items, [order("Canceled")], {}, TODAY)
    assert items[0]["state"] == "flagged" and items[0]["orders"] == 0


def test_old_orders_kept_when_not_in_new_pull():
    items = [bet()]
    judge.apply(items, [order(oid="O1")], {}, TODAY)
    judge.apply(items, [order(oid="O2")], {}, TODAY)
    assert items[0]["orders"] == 2


def test_enhance_bets_use_their_sku():
    items = [bet(variant_id="X", sku="ABC-1")]
    judge.apply(items, [{**order(), "sku": "ABC-1"}], {}, TODAY)
    assert items[0]["orders"] == 1


def test_queued_and_failed_untouched():
    items = [bet(state="queued", live_on=None), bet(state="failed", live_on=None)]
    assert judge.apply(items, [order()], {}, TODAY) == []
    assert [b["state"] for b in items] == ["queued", "failed"]


def test_keeps_good_order_dates():
    items = [bet()]
    judge.apply(items, [order(), order("Canceled", oid="O2")], {}, TODAY)
    assert items[0]["order_dates"] == ["2027-01-25"]


def test_orders_before_live_on_dont_count():
    items = [bet(live_on="2027-01-28")]
    judge.apply(items, [order()], {}, TODAY)
    assert items[0]["orders"] == 0 and items[0]["state"] == "waiting"
