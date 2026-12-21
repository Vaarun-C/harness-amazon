import pytest

from harness import translate


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(translate, "_done", {})


def test_sends_each_text_once(monkeypatch):
    sent = []
    monkeypatch.setattr(translate, "remote", lambda xs: sent.extend(xs) or [x.upper() for x in xs])
    assert translate.english(["ab", "cd", "ab"]) == {"ab": "AB", "cd": "CD"}
    assert sorted(sent) == ["ab", "cd"]


def test_falls_back_to_local_when_modal_fails(monkeypatch):
    def down(xs):
        raise ConnectionError("modal down")
    monkeypatch.setattr(translate, "remote", down)
    monkeypatch.setattr(translate, "local", lambda xs: ["local " + x for x in xs])
    assert translate.english(["ab"]) == {"ab": "local ab"}


def test_nothing_to_translate():
    assert translate.english([]) == {}
