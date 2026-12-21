import json

from harness import usage

PRICES = {"claude-opus-5-5": {"input": 10, "output": 50, "cache_5m": 12.5, "cache_1h": 20, "cache_read": 1}}


def line(req, day, out, tools=()):
    content = [{"type": "tool_use", "name": t} for t in tools]
    return json.dumps({"type": "assistant", "requestId": req, "timestamp": day + "T01:00:00Z", "message": {
        "model": "claude-opus-5-5", "content": content, "usage": {
            "input_tokens": 1_000_000, "output_tokens": out, "cache_read_input_tokens": 0,
            "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 1_000_000}}}})


def test_counts_each_request_once_and_prices_it(tmp_path):
    (tmp_path / "a.jsonl").write_text("\n".join([
        line("r1", "2026-12-21", 1_000_000, ["Bash"]), line("r1", "2026-12-21", 1_000_000, ["Read"]),
        line("r2", "2026-12-22", 0), '{"type": "user"}']))
    rows = usage.report(tmp_path, PRICES)
    assert [r["day"] for r in rows] == ["2026-12-21", "2026-12-22"]
    assert rows[0]["requests"] == 1 and rows[0]["usd"] == 10 + 20 + 50
    assert rows[0]["tools"] == {"Bash": 1, "Read": 1} and rows[1]["usd"] == 30
