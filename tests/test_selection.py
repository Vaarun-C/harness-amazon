import json

from harness import selection, sqp

HEADER = ('"Search Query","Search Query Volume","Impressions: Brand Count","Clicks: Brand Count","Cart Adds: Brand Count",'
          '"Purchases: Total Count","Purchases: Price (Median)","Purchases: Brand Count","Purchases: Same-Day Shipping Speed",'
          '"Purchases: 1D Shipping Speed","Purchases: 2D Shipping Speed","Reporting Date"')


def setup(tmp_path, monkeypatch, rows, **settings):
    (tmp_path / "r.csv").write_text('Brand=["BLUETAILS"]\n' + HEADER + "\n" + "\n".join(rows) + "\n")
    monkeypatch.setattr(sqp, "STATS", tmp_path)
    (tmp_path / "selection.json").write_text(json.dumps({"updated": "x", "source": "y", "max_fast_share": 0.5, "min_orders_for_fast_share": 30,
                                                         "price_vs_paid": 1.3, "focus": [], "avoid": []} | settings))
    monkeypatch.setattr(selection, "FILE", tmp_path / "selection.json")


def test_term_where_buyers_want_fast_delivery_is_skipped(tmp_path, monkeypatch):
    # 100 cat toy orders, 70 delivered within 2 days
    setup(tmp_path, monkeypatch, ['"cat toys","5000","4","1","0","100","249","0","10","40","20","2026-08-31"'])
    r = selection.check("cat toys")
    assert r["skip"] == "70% of 100 orders were delivered within 2 days"
    assert r["sqp"]["paid_median"] == 249 and r["sqp"]["ours"] == {"shown": 4, "clicks": 1, "carts": 0, "purchases": 0}


def test_few_orders_never_skip_and_slow_terms_pass(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, ['"dog sweater","29746","216","11","5","269","559","0","10","50","37","2026-11-30"',
                                  '"leaf lights","2000","3","0","0","10","279","0","5","3","1","2026-11-30"'])
    assert selection.check("dog sweater")["skip"] is None
    assert selection.check("leaf lights")["skip"] is None  # 90% fast, but only 10 orders


def test_terms_match_reported_searches_holding_all_their_words(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, ['"dog sweater for small dogs","6148","1","0","0","131","374","0","0","0","0","2026-11-30"',
                                  '"dog sweater","29746","1","0","0","269","559","0","0","0","0","2026-11-30"'])
    assert selection.check("sweater small")["sqp"]["matched"] == ["dog sweater for small dogs"]
    assert selection.check("dog sweater")["sqp"]["matched"] == ["dog sweater"]


def test_focus_and_dates_come_from_the_file(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, [], focus=[{"kind": "Pet winter", "terms": ["sweater"], "until": "2000-01-01", "why": "w"},
                                            {"kind": "Cat houses", "terms": ["cat house"], "why": "w"},
                                            {"kind": "Costumes", "terms": ["costume"], "from": "2999-09-01", "why": "w"}])
    p = selection.plan()
    assert [f["kind"] for f in p["focus"]] == ["Cat houses"] and [f["kind"] for f in p["later"]] == ["Costumes"]
    assert selection.check("cat house big")["focus"] == "Cat houses" and selection.check("dog sweater")["focus"] is None


def test_dearer_compares_with_what_shoppers_paid(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, ['"cat sweater","11317","1","0","0","172","480","0","0","0","0","2026-11-30"'])
    c = selection.check("cat sweater")
    assert selection.dearer(700, c) == "ASP 700 is over 1.3x the Rs 480 shoppers paid"
    assert selection.dearer(600, c) is None and selection.dearer(600, {"sqp": None}) is None


def test_live_selection_file_is_valid():
    p = selection.plan()
    assert p["focus"] and p["avoid"] and set(p["limits"]) == {"max_fast_share", "min_orders_for_fast_share", "price_vs_paid"}
