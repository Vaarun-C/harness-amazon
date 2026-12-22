# Read-only setup check: changes nothing anywhere and never prints a key (errors show only their type)
import json
import logging
import os
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a script, harness/ is one level up

from harness import amazon, judge, nayaglobal, remote, run
from harness.config import ROOT, env

logging.getLogger("httpx").setLevel(logging.WARNING)  # request URLs carry the Keepa key
KEYS = ["NAYAGLOBAL_API_KEY", "KEEPA_API_KEY", "ESHWAR_CLIENT_ID", "ESHWAR_CLIENT_SECRET", "ESHWAR_REFRESH_TOKEN",
        "ESHWAR_SELLER_ID", "S3_BUCKET"]
bet = next(b for b in json.loads((ROOT / "bets.json").read_text()) if b.get("asin"))


def s3():
    import boto3
    boto3.client("s3", region_name="ap-south-1").head_bucket(Bucket=env("S3_BUCKET"))


def modal_apps():
    import modal
    for app, name in remote.APPS:
        try:
            modal.Cls.from_name(app, name).hydrate()
        except modal.exception.NotFoundError:
            return f"{app} not deployed in this account (run scripts/setup_modal.py)"


def modal_spend():
    usd = run.modal_spend()
    return f"${usd} (limit ${run.MODAL_LIMIT_USD})", usd < run.MODAL_LIMIT_USD


checks = {
    "UTF-8 mode": lambda: None if sys.platform != "win32" or sys.flags.utf8_mode else "run setx PYTHONUTF8 1, then reopen the terminal",
    ".env keys present": lambda: [k for k in KEYS if not os.environ.get(k)] or None,
    "Nayaglobal": lambda: nayaglobal.product(bet["product_id"]) and None,
    "Keepa": lambda: None if "tokensLeft" in httpx.get("https://api.keepa.com/token", params={"key": env("KEEPA_API_KEY")}, timeout=30).json() else "no token reply",
    "Amazon SP-API (eshwar)": lambda: None if amazon.listing(judge.sku(bet)).get("summaries") else "listing not readable",
    "S3 image bucket": s3,
    "Modal apps": modal_apps,
    "Modal spend this month": modal_spend,
}
for name, check in checks.items():
    try:
        result = check()
        result, ok = result if isinstance(result, tuple) else (result, not result)
        label = "OK  " if ok else "FAIL"
        print(f"{label} {name}{': ' + str(result) if result else ''}")
    except Exception as e:
        print(f"FAIL {name}: {type(e).__name__}")
