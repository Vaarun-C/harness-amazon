# Bets, tried variants and Modal work live in S3 behind a Lambda (bets_lambda/), shared by every laptop and the nightly run
import gzip
import json
import time

import httpx

from harness.config import env


def _post(body):
    return httpx.post(env("BETS_URL"), content=body, timeout=60,
                      headers={"x-bets-key": env("BETS_KEY"), "content-type": "application/gzip"})


def _ask(**ask):
    body = gzip.compress(json.dumps(ask, ensure_ascii=False).encode())
    for wait in (1, 3, 8, None):  # saving twice does no harm, so any failure is worth another try
        try:
            r = _post(body)
            if r.is_success:
                return r.json()
            problem = f"{r.status_code}: {r.text[:300]}"
        except httpx.TransportError as e:
            problem = repr(e)
        if wait is None or problem.startswith(("400", "403")):
            raise RuntimeError(f"Bets store failed, {ask['action']} of {ask['name']} not done: {problem}")
        time.sleep(wait)


def read(name):
    return _ask(action="read", name=name, claims=True)  # claims: this code claims products before pulling them


def claim(ids, laptop, name, account):
    return _ask(action="claim", name="claims", ids=ids, who={"laptop": laptop, "name": name, "account": account})


def merge(name, changes):
    # changes: {id: {field: value}}, only what is new or different
    if changes:
        _ask(action="merge", name=name, changes=changes)
