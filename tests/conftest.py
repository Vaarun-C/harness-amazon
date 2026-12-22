import pytest

from harness import price


@pytest.fixture(autouse=True)
def fixed_rate(monkeypatch):
    monkeypatch.setattr(price, "usd_to_rmb", lambda: 7.2)  # no network in tests
