import json

from harness import run


def test_start_checks_choices_and_modal_spend(monkeypatch):
    assert "refused" in run.start("aliexpress", "amazon_in_eshwar")
    monkeypatch.setattr(run, "modal_spend", lambda: 30.0)
    assert "over $30" in run.start("nayaglobal", "amazon_in_eshwar")["refused"]
    assert run.options()["modal"]["ok"] is False


def test_tools_keep_to_the_runs_source_and_destination():
    assert run.check(source="nayaglobal", destination="amazon_in_eshwar") is None
    assert "not eshwar_listings" in run.check(source="eshwar_listings")
    run.CURRENT.unlink()
    assert "no run started" in run.check(destination="amazon_in_eshwar")


def test_modal_by_variant_splits_each_day_by_photos(tmp_path, monkeypatch):
    run.log_modal_work({"A": 3, "B": 1, "C": 0})
    day = json.loads((tmp_path / "modal_work.jsonl").read_text().splitlines()[0])["day"]
    bill = [{"description": "harness-ocr", "interval_start": day + "T00:00:00", "cost": "0.30"},
            {"description": "harness-upscale", "interval_start": day + "T00:00:00", "cost": "0.10"},
            {"description": "other-app", "interval_start": day + "T00:00:00", "cost": "9"}]
    monkeypatch.setattr(run.subprocess, "run", lambda *a, **k: type("R", (), {"stdout": json.dumps(bill)}))
    assert run.modal_by_variant() == {"A": 0.3, "B": 0.1}
