import pytest

from harness import price


@pytest.fixture(autouse=True)
def fixed_rate(monkeypatch):
    monkeypatch.setattr(price, "usd_to_rmb", lambda: 7.2)  # no network in tests


@pytest.fixture(autouse=True)
def open_run(monkeypatch, tmp_path):
    # tests run as a Nayaglobal -> Amazon.in run unless they change it
    from harness import run
    monkeypatch.setattr(run, "CURRENT", tmp_path / "current.json")
    monkeypatch.setattr(run, "MODAL_WORK", tmp_path / "modal_work.jsonl")
    monkeypatch.setattr(run, "modal_spend", lambda: 10.0)
    run.start("nayaglobal", "amazon_in_eshwar")
