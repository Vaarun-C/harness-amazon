import pytest

from harness import keepa


def product(asin, sold, price, rank):
    return {"asin": asin, "title": asin + " title", "monthlySold": sold, "stats": {"current": [-1, price, -1, rank]}}


REPLY = {"tokensLeft": 100, "refillIn": 1000, "products": [
    product("A1", 200, 14500, 1589), product("A2", 900, 26300, 670), product("A3", None, 10900, -1)]}


def test_demand_summarises(monkeypatch):
    monkeypatch.setattr(keepa, "_get", lambda params: REPLY)
    d = keepa.demand("bottle brush")
    assert d["sellers"] == 3 and d["monthly_sold"] == 1100 and d["best_rank"] == 670
    assert d["prices"] == [109, 145, 263]
    assert [t["asin"] for t in d["top"]] == ["A2", "A1", "A3"]
    assert d["top"][0] == {"asin": "A2", "title": "A2 title", "price": 263, "monthly_sold": 900, "rank": 670}


def test_waits_when_out_of_tokens(monkeypatch):
    replies = [{"tokensLeft": -5, "refillIn": 10, "error": {"message": "not enough tokens"}}, REPLY]
    sleeps = []
    monkeypatch.setattr(keepa, "_get", lambda params: replies.pop(0))
    monkeypatch.setattr(keepa.time, "sleep", sleeps.append)
    assert keepa.demand("x")["sellers"] == 3
    assert sleeps == [0.01]


def test_keeps_served_result_even_with_negative_tokens(monkeypatch):
    calls = []
    monkeypatch.setattr(keepa, "_get", lambda params: calls.append(1) or {**REPLY, "tokensLeft": -3})
    monkeypatch.setattr(keepa.time, "sleep", lambda s: pytest.fail("no wait expected"))
    assert keepa.demand("x")["sellers"] == 3 and len(calls) == 1
