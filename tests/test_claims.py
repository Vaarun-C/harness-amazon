from concurrent.futures import ThreadPoolExecutor

import pytest

import server
from harness import amazon, bets, claims, funnel, run, store
from test_funnel import fake  # noqa: F401


@pytest.fixture
def use(monkeypatch, tmp_path):
    return lambda name: monkeypatch.setattr(claims, "FILE", tmp_path / name)


def expire(cloud):
    cloud.fill("claims", {i: c | {"until": 0} for i, c in cloud.data("claims").items()})


def test_only_one_laptop_gets_a_product(cloud, use):
    use("one")
    assert claims.claim(["A", "B"]) == {"mine": ["A", "B"], "taken": {}}
    use("two")
    got = claims.claim(["B", "C"])
    assert got["mine"] == ["C"] and got["taken"]["B"]["account"] == "Asha"


def test_two_laptops_asking_at_the_same_moment(cloud):
    ids = [f"P{i}" for i in range(20)]
    ask = lambda laptop: store.claim(ids, laptop, laptop, "Asha")["mine"]
    with ThreadPoolExecutor(6) as pool:
        got = list(pool.map(ask, [f"L{i}" for i in range(6)]))
    assert sorted(i for mine in got for i in mine) == sorted(ids)


def test_a_claim_frees_up_when_it_expires(cloud, use):
    use("one")
    claims.claim(["A"])
    expire(cloud)
    use("two")
    assert claims.current() == [] and claims.claim(["A"])["mine"] == ["A"]


def test_any_claim_restarts_the_clock_for_all_a_laptop_holds(cloud, use):
    use("one")
    claims.claim(["A"])
    soon = claims.time.time() + 60
    cloud.fill("claims", {"A": cloud.data("claims")["A"] | {"until": soon}, "Z": {"laptop": "other", "name": "z", "account": "z", "until": soon}})
    claims.claim(["B"])
    held = cloud.data("claims")
    assert held["A"]["until"] == held["B"]["until"] > soon + 11 * 3600 and held["Z"]["until"] == soon


def test_a_batch_leaves_out_what_another_laptop_holds_but_comes_back_for_it(fake, cloud, use):
    use("one")
    assert claims.claim(["P5"])["mine"] == ["P5"]
    use("two")
    assert [v["id"] for v in funnel.next_batch(["x"], size=9, existing=[])] == ["V4", "V5"]
    assert "x" not in cloud.data("tried")["pages"]  # the page isn't finished: P5 may free up
    assert ("/products/detail", {"product_id": "P5"}) not in fake
    expire(cloud)
    assert [v["id"] for v in funnel.next_batch(["x"], size=9, existing=[])] == ["V6"]


def test_a_page_all_held_moves_on_to_the_next(cloud, use, monkeypatch):
    pages = {1: ([{"id": "A"}], True), 2: ([{"id": "B"}], False)}
    monkeypatch.setattr(funnel, "search", lambda q, page, platform: pages[page])
    monkeypatch.setattr(funnel, "_variants", lambda row, *a: [{"id": "V" + row["id"], "options": {}, "weight_kg": 0.1}])
    monkeypatch.setattr(funnel, "reject", lambda v: None)
    use("one")
    claims.claim(["A"])
    use("two")
    assert [v["id"] for v in funnel.next_batch(["x"], size=5, existing=[])] == ["VB"]
    assert "x" not in cloud.data("tried")["pages"]


def test_the_rest_of_a_half_pulled_product_stays_with_its_laptop(fake, cloud, use):
    use("one")
    assert [v["id"] for v in funnel.next_batch(["x"], size=2, existing=[])] == ["V6", "V4"]
    use("two")
    assert funnel.next_batch(["x"], size=2, existing=[]) == []
    use("one")
    assert [v["id"] for v in funnel.next_batch(["x"], size=2, existing=[])] == ["V5"]


def test_siblings_skip_and_name_a_product_another_laptop_holds(fake, cloud, use, monkeypatch):
    use("one")
    claims.claim(["P4"])
    use("two")
    monkeypatch.setattr(server, "_survivors", lambda kept, checks: {"variants": kept})
    out = server.sibling_batch(["P4", "P5"])
    assert [v["id"] for v in out["variants"]] == ["V6"] and list(out["held_by_another_laptop"]) == ["P4"]


def test_saving_and_listing_refuse_what_another_laptop_holds(cloud, use, monkeypatch):
    monkeypatch.setattr(server, "_variant", lambda v: {"id": "V1", "product_id": "P1", "title": "Box", "asp": 499, "kg": 0.2})
    cloud.fill_bets([{"n": 1, "variant_id": "V1", "product_id": "P1", "state": "queued", "photos": ["a"], "notes": "old"}])
    monkeypatch.setattr(amazon, "put_listing", lambda *a, **k: pytest.fail("listed"))
    monkeypatch.setattr(amazon, "patch_listing", lambda *a, **k: pytest.fail("patched"))
    use("one")
    claims.claim(["P1", "SKU1"])
    use("two")
    for out in (server.save_photo_verdict("V1", ["b"], "x"), server.save_demand(["V1"], "new"), server.list_bet("V1", {}),
                server.enhance_bet("SKU1", "HOME", [], "x")):
        assert "Asha" in out["refused"]
    assert bets.load()[0]["notes"] == "old"


def test_enhance_candidates_claims_what_it_returns(cloud, use, monkeypatch):
    monkeypatch.setattr(run, "check", lambda **k: None)
    monkeypatch.setattr(amazon, "traffic", lambda a, b: {"B1": 30, "B2": 20, "B3": 10})
    monkeypatch.setattr(amazon, "orders_since", lambda d: [])
    monkeypatch.setattr(amazon, "skus_for", lambda asins: {a: "S" + a[1] for a in asins})
    use("one")
    assert [r["sku"] for r in server.enhance_candidates(1)] == ["S1"]
    use("two")
    assert [r["sku"] for r in server.enhance_candidates(5)] == ["S2", "S3"]


def test_code_from_before_claims_is_told_to_update(cloud):
    with pytest.raises(RuntimeError, match="git pull"):
        store._ask(action="read", name="tried")


def test_claims_tool_shows_who_has_what(cloud, use):
    use("one")
    claims.claim(["A", "B"])
    [row] = server.claims_now()
    assert row["account"] == "Asha" and row["ids"] == ["A", "B"] and row["this_laptop"] and row["free_at"]


def test_a_reworked_listing_has_no_product_id(cloud):
    cloud.fill_bets([{"n": 1, "variant_id": "SKU1", "sku": "SKU1", "kind": "enhance", "state": "live"}])
    assert server.save_demand(["SKU1"], "sells") == {"saved": ["SKU1"]}
    assert claims.current()[0]["ids"] == ["SKU1"]
