import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from harness.config import ROOT

# Claude Code keeps a project's logs under its path with every other character made "-" (C:\x -> C--x on Windows)
LOGS = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(ROOT))
# USD per million tokens, from platform.claude.com/docs/en/about-claude/pricing (21 Dec 2026)
PRICES = {
    "claude-opus-5-5": {"input": 4, "output": 20, "cache_5m": 5, "cache_1h": 8, "cache_read": 0.2},
    "claude-sonnet-5-5": {"input": 2, "output": 10, "cache_5m": 2.5, "cache_1h": 4, "cache_read": 0.1},
    "claude-haiku-5-5": {"input": 0.1, "output": 0.5, "cache_5m": 0.125, "cache_1h": 0.2, "cache_read": 0.01},
    "claude-fable-5-2": {"input": 8, "output": 40, "cache_5m": 10, "cache_1h": 16, "cache_read": 0.2},
}


def _requests(folder):
    seen = {}
    for path in Path(folder).rglob("*.jsonl"):
        for text in path.open():
            d = json.loads(text)
            msg = d.get("message") or {}
            if d.get("type") != "assistant" or not msg.get("usage"):
                continue
            r = seen.setdefault(d["requestId"], {"day": d["timestamp"][:10], "model": msg["model"], "tools": Counter()})
            r["usage"] = msg["usage"]
            r["tools"].update(c["name"] for c in msg.get("content", []) if c.get("type") == "tool_use")
    return seen.values()


def report(folder=LOGS, prices=PRICES):
    days = defaultdict(lambda: {"requests": 0, "tokens": Counter(), "usd": 0.0, "tools": Counter()})
    for r in _requests(folder):
        u, p, day = r["usage"], prices.get(r["model"], {}), days[r["day"]]
        cache = u.get("cache_creation") or {}
        tokens = {"input": u.get("input_tokens", 0), "output": u.get("output_tokens", 0),
                  "cache_5m": cache.get("ephemeral_5m_input_tokens", 0), "cache_1h": cache.get("ephemeral_1h_input_tokens", 0),
                  "cache_read": u.get("cache_read_input_tokens", 0)}
        day["requests"] += 1
        day["tokens"].update(tokens)
        day["usd"] += sum(n * p.get(k, 0) for k, n in tokens.items()) / 1e6
        day["tools"].update(r["tools"])
    return [{"day": d, **v, "tokens": dict(v["tokens"]), "tools": dict(v["tools"]), "usd": round(v["usd"], 2)}
            for d, v in sorted(days.items())]
