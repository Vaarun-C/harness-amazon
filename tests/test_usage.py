import json

from harness import usage

PRICES = {"claude-opus-5-5": {"input": 10, "output": 50, "cache_5m": 12.5, "cache_1h": 20, "cache_read": 1}}


def line(req, day, out, tools=(), inputs=None):
    content = [{"type": "tool_use", "name": t, "input": (inputs or {}).get(t, {})} for t in tools]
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


def test_by_variant_splits_requests_sessions_and_fields(tmp_path):
    v1, v2 = "101000000000000001", "101000000000000002"
    draft = {"title": "x" * 10, "bullets": ["y" * 28], "hsn": "1"}
    (tmp_path / "s1.jsonl").write_text("\n".join([
        line("r1", "2026-12-21", 0, ["mcp__bets__list_bet"], {"mcp__bets__list_bet": {"variant_id": v1, "draft": draft}}),
        line("r2", "2026-12-21", 0, ["Bash"], {"Bash": {"command": f"ls work/{v1} work/{v2}"}}),
        line("r3", "2026-12-21", 0, ["Read"])]))
    (tmp_path / "s2.jsonl").write_text(line("r4", "2026-12-21", 0))  # names no variant: nobody's
    costs = usage.by_variant(tmp_path, PRICES)
    # each request costs $30; r1 to v1, r2 halved, r3 shared by v1 and v2
    assert costs[v1]["claude_usd"] == 30 + 15 + 15 and costs[v2]["claude_usd"] == 30
    assert costs[v1]["claude_tokens"] == 2_000_000 * 2 and costs[v2]["fields"] == {}


def test_fields_split_output_tokens_by_length(tmp_path):
    draft = {"title": "x" * 8, "keywords": "y" * 18, "extra": {}}
    (tmp_path / "s.jsonl").write_text(line("r1", "2026-12-21", 1000, ["list_bet"],
                                           {"list_bet": {"variant_id": "101000000000000001", "draft": draft}}))
    fields = usage.by_variant(tmp_path, PRICES)["101000000000000001"]["fields"]
    assert fields["keywords"] == 2 * fields["title"] and set(fields) == {"title", "keywords", "attributes"}


def test_account_is_unknown_when_nobody_is_signed_in(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "none"))
    assert usage.account() == {"name": "unknown", "email": None}
