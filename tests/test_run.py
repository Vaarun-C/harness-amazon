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
