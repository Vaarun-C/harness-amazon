import copy
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from harness import bets, store
from harness.config import ROOT


def test_two_sessions_changing_the_same_bet_both_keep_their_change(cloud):
    cloud.fill_bets([{"variant_id": "V1", "n": 1, "visits": 0, "photos": ["old"]}])
    with bets.edit() as mine:
        store.merge("bets", {"V1": {"visits": 12}})  # the nightly run saves while this session is still working
        mine[0]["photos"] = ["new"]
    assert bets.load() == [{"variant_id": "V1", "n": 1, "visits": 12, "photos": ["new"]}]


def test_many_saves_at_once_lose_nothing_and_never_share_a_number(cloud):
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda i: store.merge("bets", {f"V{i}": {"variant_id": f"V{i}", "n": 1}}), range(12)))
    assert [b["n"] for b in bets.load()] == list(range(1, 13))


def test_saving_twice_changes_nothing(cloud):
    for _ in range(2):
        store.merge("bets", {"V1": {"variant_id": "V1", "n": 1}, "V2": {"variant_id": "V2", "n": 2}})
    assert [(b["variant_id"], b["n"]) for b in bets.load()] == [("V1", 1), ("V2", 2)]


def test_nothing_changed_writes_nothing(cloud):
    cloud.fill_bets([{"variant_id": "V1", "n": 1}])
    before = copy.deepcopy(cloud.files)
    with bets.edit():
        pass
    assert cloud.files == before


def test_a_store_that_is_down_or_missing_a_file_stops_the_work(cloud, monkeypatch):
    del cloud.files["bets.json.gz"]
    monkeypatch.setattr(store, "_post", lambda body, post=store._post: _as_lambda(post, body))
    with pytest.raises(RuntimeError, match="read of bets not done"):
        bets.load()


def _as_lambda(post, body):
    try:
        return post(body)
    except KeyError:  # a crash inside a Lambda reaches the caller as a 502
        return store.httpx.Response(502, text="Internal Server Error")


def test_wrong_key_is_refused_at_once(cloud, monkeypatch):
    from bets_lambda import handler
    out = handler.handler({"headers": {"x-bets-key": "wrong"}, "body": ""}, None)
    assert out["statusCode"] == 403


@pytest.mark.skipif(not (ROOT / "bets.json").exists(), reason="the files moved to S3")
def test_the_move_keeps_every_record(cloud, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    from setup_bets import from_files
    files = from_files()
    for name, data in files.items():
        cloud.fill(name, data)
    assert bets.load() == json.loads((ROOT / "bets.json").read_text())
    tried = json.loads((ROOT / "runs" / "tried.json").read_text())
    now = store.read("tried")
    assert sorted(now["products"]) == tried["products"] and now["variants"] == tried["variants"] and now["pages"] == tried["pages"]
    lines = [json.loads(l) for l in (ROOT / "runs" / "modal_work.jsonl").read_text().splitlines()]
    assert sum(w["photos"] for w in lines) == sum(sum(d["photos"].values()) for d in store.read("modal_work").values())
