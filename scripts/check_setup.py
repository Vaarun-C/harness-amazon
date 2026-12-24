# Read-only setup check: changes nothing anywhere and never prints a key (errors show only their type)
import json
import logging
import os
import sys
from functools import cache
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a script, harness/ is one level up

from harness import amazon, bets, cj, judge, nayaglobal, remote, run
from harness.config import ROOT, env

logging.getLogger("httpx").setLevel(logging.WARNING)  # request URLs carry the Keepa key
KEYS = ["NAYAGLOBAL_API_KEY", "KEEPA_API_KEY", "ESHWAR_CLIENT_ID", "ESHWAR_CLIENT_SECRET", "ESHWAR_REFRESH_TOKEN",
        "ESHWAR_SELLER_ID", "UPLOAD_URL", "UPLOAD_KEY", "MODAL_URL", "MODAL_KEY", "BETS_URL", "BETS_KEY"]


@cache
def bet():
    return next(b for b in bets.load() if b.get("asin"))


def image_upload():
    # an empty photo is refused after the key is checked, so nothing is saved
    status = httpx.post(env("UPLOAD_URL"), headers={"x-upload-key": env("UPLOAD_KEY")}, timeout=30).status_code
    return None if status == 400 else f"answered {status}" + (" (wrong UPLOAD_KEY)" if status == 403 else "")


def modal_apps():
    missing = remote.ask("status")["missing_apps"]
    return f"{', '.join(missing)} not on the Modal account in use (Varun runs scripts/setup_modal.py)" if missing else None


def modal_spend():
    usd = run.modal_spend()
    return f"${usd} (limit ${run.MODAL_LIMIT_USD})", usd < run.MODAL_LIMIT_USD


checks = {
    "UTF-8 mode": lambda: None if sys.platform != "win32" or sys.flags.utf8_mode else "run setx PYTHONUTF8 1, then reopen the terminal",
    ".env keys present": lambda: [k for k in KEYS if not os.environ.get(k)] or None,
    "Bets store": lambda: bet() and None,
    "Nayaglobal": lambda: nayaglobal.product(bet()["product_id"]) and None,
    **({"CJ Dropshipping": lambda: None if cj.search("pet brush", 1)[0] else "search found nothing"} if os.environ.get("CJ_API_KEY") else {}),
    "Keepa": lambda: None if "tokensLeft" in httpx.get("https://api.keepa.com/token", params={"key": env("KEEPA_API_KEY")}, timeout=30).json() else "no token reply",
    "Amazon SP-API (eshwar)": lambda: None if amazon.listing(judge.sku(bet())).get("summaries") else "listing not readable",
    "Image upload": image_upload,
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
