import json
import os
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



def account():
    # the Claude account signed in to Claude Code on this laptop, read each time: people switch with /login
    path = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home()) / ".claude.json"
    who = (json.loads(path.read_text()).get("oauthAccount") if path.exists() else None) or {}
    return {"name": who.get("displayName") or who.get("fullName") or "unknown", "email": who.get("emailAddress")}


def _requests(folder):
    seen = {}
    for path in Path(folder).rglob("*.jsonl"):
        session = path.relative_to(folder).parts[0].removesuffix(".jsonl")  # a subagent's log counts with its session
        for text in path.open():
            d = json.loads(text)
            msg = d.get("message") or {}
            if d.get("type") != "assistant" or not msg.get("usage"):
                continue
            r = seen.setdefault(d.get("requestId") or msg.get("id"), {"day": d["timestamp"][:10], "model": msg["model"], "session": session,
                                                 "tools": Counter(), "calls": [], "chars": 0})
            r["usage"] = msg["usage"]
            for c in msg.get("content", []):
                r["chars"] += len(json.dumps(c.get("input") or c.get("text") or c.get("thinking") or ""))
                if c.get("type") == "tool_use":
                    r["tools"][c["name"]] += 1
                    r["calls"].append(c)
    return seen.values()


def _cost(r, prices):
    u, p = r["usage"], prices.get(r["model"], {})
    cache = u.get("cache_creation") or {}
    tokens = {"input": u.get("input_tokens", 0), "output": u.get("output_tokens", 0),
              "cache_5m": cache.get("ephemeral_5m_input_tokens", 0), "cache_1h": cache.get("ephemeral_1h_input_tokens", 0),
              "cache_read": u.get("cache_read_input_tokens", 0)}
    return tokens, sum(n * p.get(k, 0) for k, n in tokens.items()) / 1e6


def report(folder=LOGS, prices=PRICES):
    days = defaultdict(lambda: {"requests": 0, "tokens": Counter(), "usd": 0.0, "tools": Counter()})
    for r in _requests(folder):
        tokens, usd = _cost(r, prices)
        day = days[r["day"]]
        day["requests"] += 1
        day["tokens"].update(tokens)
        day["usd"] += usd
        day["tools"].update(r["tools"])
    return [{"day": d, **v, "tokens": dict(v["tokens"]), "tools": dict(v["tools"]), "usd": round(v["usd"], 2)}
            for d, v in sorted(days.items())]


VARIANT = re.compile(r"\b\d{18}\b")
FIELDS = ("title", "bullets", "description", "keywords")


def by_variant(folder=LOGS, prices=PRICES):
    # A request's cost goes to the variants its tool calls name; a session's other requests are shared evenly by the
    # variants it named. Fields: the output tokens of each list_bet request, split by each field's share of its text.
    out = defaultdict(lambda: {"tokens": 0, "usd": 0.0, "fields": Counter()})
    pooled = defaultdict(lambda: [0, 0.0, set()])
    for r in _requests(folder):
        tokens, usd = _cost(r, prices)
        total = sum(tokens.values())
        ids = set(VARIANT.findall(json.dumps([c.get("input") for c in r["calls"]])))
        pool = pooled[r["session"]]
        pool[2] |= ids
        if not ids:
            pool[0] += total
            pool[1] += usd
        for v in ids:
            out[v]["tokens"] += total / len(ids)
            out[v]["usd"] += usd / len(ids)
        for c in r["calls"]:
            if c["name"].endswith("list_bet") and (draft := (c.get("input") or {}).get("draft")):
                share = r["usage"].get("output_tokens", 0) / max(r["chars"], 1)
                fields = out[c["input"]["variant_id"]]["fields"]
                for k, v in draft.items():
                    fields[k if k in FIELDS else "attributes"] += len(json.dumps(v)) * share
    for tokens, usd, ids in pooled.values():
        for v in ids:
            out[v]["tokens"] += tokens / len(ids)
            out[v]["usd"] += usd / len(ids)
    return {v: {"claude_tokens": round(c["tokens"]), "claude_usd": round(c["usd"], 4),
                "fields": {k: round(n) for k, n in c["fields"].items()}} for v, c in out.items()}
