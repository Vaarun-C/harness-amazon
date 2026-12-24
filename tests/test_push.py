import json

import httpx
import pytest

import server
from harness import amazon, bets, cj, funnel, images, nayaglobal, photos, price, push, run

SIZES = {"length": 30.0, "width": 10.0, "height": 5.0}


def cj_variant(vid, color, size):
    return {"id": vid, "product_id": "CJ1", "title": "Dog brush", "options": {"Color": color, "Size": size}, "image": f"{vid}.jpg",
            "images": ["a", "b", "c"], "price": {"amount": 1.5}, "weight_kg": 0.2, "dimensions": SIZES, "category": {"top": "Pet"}}


CJ = [cj_variant("c1", "Red", "XL"), cj_variant("c2", "Blue", "XL"), cj_variant("c3", "Coffee", "XL")]
KEPT = [v | {"asp": 400, "kg": 0.3, "on_nayaglobal": False} for v in CJ[:2]]
# Nayaglobal orders options its own way and doesn't carry Coffee
ADDED = {"status": "added", "product": {"id": "1020000009999", "variants": [
    {"id": "102000000999900001", "options": {"Size": "XL", "Color": "Red"}, "price": {"amount": 2.0}},
    {"id": "102000000999900002", "options": {"Size": "XL", "Color": "Blue"}, "price": {"amount": 2.0}}]}}
LONG = "Dog cooling mat " * 9  # 144 characters
LISTING = {"title": "Dog Grooming Brush", "description": "d", "bullet_points": ["a", "b", "c"]}


@pytest.fixture
def sent(monkeypatch, tmp_path):
    monkeypatch.setenv("CJ_API_KEY", "k")
    run.start("cj", "nayaglobal+amazon_in_eshwar")
    monkeypatch.setattr(server, "LATEST", tmp_path / "latest.json")
    server.LATEST.write_text(json.dumps({"kept": KEPT}))
    monkeypatch.setattr(images, "WORK", tmp_path)
    monkeypatch.setattr(images, "fetch", lambda v: [v["id"] + ".jpg"])
    monkeypatch.setattr(images, "qa_main", lambda p: [])
    monkeypatch.setattr(images, "upload", lambda paths: ["https://x/" + p for p in paths])
    monkeypatch.setattr(push.chinese, "prefetch", lambda paths: None)
    monkeypatch.setattr(photos, "for_product", lambda vs: {v["id"]: {"kept": [v["id"] + ".jpg"]} for v in vs})
    monkeypatch.setattr(cj, "variants", lambda pid: CJ)
    monkeypatch.setattr(amazon, "listing", lambda sku: None)
    calls = []
    monkeypatch.setattr(nayaglobal, "call", lambda path, body, timeout=60: calls.append((path, body)) or ADDED)
    return calls


def test_push_sends_every_variant_and_no_price_then_uses_nayaglobals_id_and_price(sent):
    out = server.push_nayaglobal("CJ1", LISTING, ["main.jpg"])
    [(path, body)] = sent
    assert path == "/products/import" and "price" not in json.dumps(body)
    assert body["listing"]["source_title"] == "Dog brush" and body["listing"]["images"] == ["https://x/main.jpg"]
    assert body["listing"]["variants"][2] == {"options": ["Coffee", "XL"], "image": "https://x/c3.jpg", "weight_kg": 0.2,
                                              "length_cm": 30.0, "width_cm": 10.0, "height_cm": 5.0}
    assert [(v["id"], v["cj_id"], v["asp"]) for v in out["variants"]] == [
        ("102000000999900001", "c1", price.asp(2.0, 0.3)), ("102000000999900002", "c2", price.asp(2.0, 0.3))]


def test_a_bet_is_saved_under_the_nayaglobal_id_only(sent):
    assert "push_nayaglobal" in server.save_photo_verdict("c1", ["main.jpg"], "clean")["refused"]
    server.push_nayaglobal("CJ1", LISTING, ["main.jpg"])
    server.save_photo_verdict("102000000999900001", ["main.jpg"], "clean")
    [bet] = bets.load()
    assert (bet["variant_id"], bet["product_id"], bet["cj_id"]) == ("102000000999900001", "1020000009999", "c1")


def test_push_again_gives_the_same_ids(sent):
    first = server.push_nayaglobal("CJ1", LISTING, ["main.jpg"])
    assert server.push_nayaglobal("CJ1", LISTING, ["main.jpg"]) == first


def test_a_variant_already_on_amazon_is_left_out(sent, monkeypatch):
    monkeypatch.setattr(amazon, "listing", lambda sku: {"sku": sku} if sku.endswith("1") else None)
    out = server.push_nayaglobal("CJ1", LISTING, ["main.jpg"])
    assert [v["cj_id"] for v in out["variants"]] == ["c2"] and list(out["left_out"]) == ["c1"]


def test_a_variant_without_a_clean_photo_needs_one(sent, monkeypatch):
    monkeypatch.setattr(photos, "for_product", lambda vs: {v["id"]: {"kept": [] if v["id"] == "c3" else ["x.jpg"]} for v in vs})
    assert server.push_nayaglobal("CJ1", LISTING, ["main.jpg"])["variants"] == ["c3"] and not sent
    assert server.push_nayaglobal("CJ1", LISTING, ["main.jpg"], {"c3": "own.jpg"})["status"] == "added"


def test_nayaglobals_refusal_is_passed_on(sent, monkeypatch):
    def refuse(path, body, timeout):
        raise nayaglobal.Refused(path, {"code": "NEEDS_CHECKING"})
    monkeypatch.setattr(nayaglobal, "call", refuse)
    assert server.push_nayaglobal("CJ1", LISTING, ["main.jpg"])["refused"]["code"] == "NEEDS_CHECKING"
    assert [v["id"] for v in server._kept()] == ["c1", "c2"]


def test_a_batch_skips_what_nayaglobal_has(sent, cloud, monkeypatch):
    pages = {None: {"products": [{"title": "Cat  Bowl!"}, {"title": LONG[:140]}], "next": "7"}, "7": {"products": [], "next": None}}
    monkeypatch.setattr(nayaglobal, "call", lambda path, body: pages[body.get("after")])
    monkeypatch.setattr(cj, "search", lambda q, page: ([{"id": "CJ0", "title": "cat bowl"}, {"id": "CJ2", "title": LONG}, {"id": "CJ1", "title": "Dog brush"}], False))
    asked = []
    monkeypatch.setattr(cj, "variants", lambda pid: asked.append(pid) or CJ)
    assert [v["on_nayaglobal"] for v in funnel.next_batch(["x"], existing=[], platform=run.platform())] == [False] * 3
    assert asked == ["CJ1"] and cloud.data("tried")["pages"] == {"cj: x": 0}


def test_a_batch_stops_when_the_import_isnt_live(sent, monkeypatch):
    def gone(path, body):
        raise nayaglobal.Gone(body)
    monkeypatch.setattr(nayaglobal, "call", gone)
    with pytest.raises(RuntimeError, match="isn't live"):
        funnel.next_batch(["x"], existing=[], platform="cj")


def test_cj_goes_to_both_and_needs_its_key(monkeypatch):
    monkeypatch.setenv("CJ_API_KEY", "k")
    assert "refused" in run.start("cj", "amazon_in_eshwar") and "refused" in run.start("nayaglobal", "nayaglobal+amazon_in_eshwar")
    assert run.start("cj", "nayaglobal+amazon_in_eshwar")["source"] == "cj"
    assert run.check(sources=["cj"], destination="amazon_in_eshwar") is None
    monkeypatch.delenv("CJ_API_KEY")
    assert "CJ_API_KEY" in run.start("cj", "nayaglobal+amazon_in_eshwar")["refused"]


def test_a_passing_failure_is_tried_again_and_a_lasting_one_says_so(sent, monkeypatch):
    monkeypatch.setattr(nayaglobal.time, "sleep", lambda s: None)
    replies = [nayaglobal.Refused("/x", {"code": "SUPPLIER_UNAVAILABLE"}), nayaglobal.Refused("/x", None), httpx.ReadTimeout("slow"), ADDED]

    def call(path, body, timeout):
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
    monkeypatch.setattr(nayaglobal, "call", call)
    assert server.push_nayaglobal("CJ1", LISTING, ["main.jpg"])["status"] == "added"
    replies[:] = [httpx.ReadTimeout("slow")] * 4
    assert server.push_nayaglobal("CJ1", LISTING, ["main.jpg"])["refused"]["code"] == "NOT_FINISHED"
