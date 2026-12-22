import json
from datetime import date

import nightly
from harness import amazon, bets


def test_nightly_updates_and_writes_tracker(tmp_path, monkeypatch):
    path = tmp_path / "bets.json"
    monkeypatch.setattr(bets, "PATH", path)
    monkeypatch.setattr(nightly, "TRACKER", tmp_path / "tracker")
    path.write_text(json.dumps([
        {"n": 1, "variant_id": "V1", "kind": "new", "state": "live", "live_on": "2027-01-20", "title": "Bowl", "orders": 0,
         "cancels": 0, "visits": 0, "history": [], "asp": 499, "notes": "niche",
         "cost": {"claude_tokens": 900, "claude_usd": 0.5, "modal_usd": 0.01, "fields": {"title": 40}}},
        {"n": 2, "variant_id": "V2", "kind": "new", "state": "live", "live_on": "2026-12-01", "title": "Box", "orders": 0,
         "cancels": 0, "visits": 0, "history": [], "asp": 699, "notes": "big sales"},
        {"n": 3, "variant_id": "V3", "kind": "new", "state": "queued", "title": "Mat", "orders": 0, "cancels": 0,
         "visits": 0, "history": [], "asp": 299, "notes": ""}]))
    monkeypatch.setattr(amazon, "orders_since", lambda after: [{"sku": "V1", "order_id": "O1", "status": "Shipped", "date": "2027-01-30", "units": 1}])
    monkeypatch.setattr(amazon, "traffic", lambda start, end: {"B0V1": 12, "B0V2": 30})
    monkeypatch.setattr(amazon, "listing", lambda sku: {"summaries": [{"asin": "B0" + sku}]})

    result = nightly.run(date(2027, 1, 31))

    assert [b["n"] for b in result["winners"]] == [1] and [b["n"] for b in result["flagged"]] == [2]
    saved = json.loads(path.read_text())
    assert saved[0]["asin"] == "B0V1" and saved[0]["state"] == "winning" and saved[1]["visits"] == 30
    rows = json.loads((tmp_path / "tracker" / "bets.json").read_text())["rows"]
    assert [r["bet"] for r in rows] == [1, 2, 3]
    assert rows[0] == {"bet": 1, "title": "Bowl", "kind": "new", "category": "", "state": "winning", "asp": 499,
                       "live_on": "2027-01-20", "days_live": 11, "visits": 12, "orders": 1, "cancels": 0,
                       "asin": "B0V1", "notes": "niche", "order_dates": ["2027-01-30"], "updated": "2027-01-31", "checks": "",
                       "kg": None, "nayaglobal_kg": None, "nayaglobal_asp": None,
                       "claude_tokens": 900, "claude_usd": 0.5, "modal_usd": 0.01, "title_tokens": 40, "bullets_tokens": None,
                       "description_tokens": None, "keywords_tokens": None, "attributes_tokens": None}
    assert rows[2]["days_live"] is None
    sheet = json.loads((tmp_path / "tracker" / "sheet.json").read_text())
    assert sheet[0][:3] == ["bet", "title", "kind"] and len(sheet) == 4
    assert sheet[1][13] == '["2027-01-30"]' and sheet[3][7] == ""
