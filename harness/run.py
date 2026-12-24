import json
import os
import uuid
from collections import defaultdict
from datetime import UTC, datetime

from harness import remote, store
from harness.config import ROOT

# what the harness can already source from and list to; a run picks one of each (start_run)
SOURCES = {
    "nayaglobal": "Nayaglobal supplier catalogue (1688 products): search terms, then filter, clean photos, demand check (next_batch)",
    "cj": "New CJ Dropshipping products that Nayaglobal doesn't have: same steps, then pushed to Nayaglobal and to Amazon (push_nayaglobal)",
    "eshwar_listings": "Listings already in the Amazon.in account eshwar with visits but no orders, to rework (enhance_candidates)",
}
PLATFORMS = {"nayaglobal": "1688", "cj": "cj"}
DESTINATIONS = {
    "amazon_in_eshwar": "Amazon.in, seller account eshwar: new listings, variation families, reworked listings",
    "nayaglobal+amazon_in_eshwar": "Nayaglobal's catalogue first (it sets the price and the id), then Amazon.in with both: only for source cj",
}
MODAL_LIMIT_USD = 30
CURRENT = ROOT / "runs" / "current.json"


def modal_spend():
    return remote.ask("spend")["spend_usd"]


def log_modal_work(photos_by_variant):
    day = datetime.now(UTC).date().isoformat()  # Modal bills by UTC day
    store.merge("modal_work", {uuid.uuid4().hex: {"day": day, "photos": {v: n for v, n in photos_by_variant.items() if n}}})


def modal_by_variant():
    # each day's harness app cost, split by the photos each variant sent to Modal that day
    work = [{"day": w["day"], "variant": v, "photos": n} for w in store.read("modal_work").values() for v, n in w["photos"].items()]
    if not work:
        return {}
    bill = defaultdict(float)
    for r in remote.ask("costs", start=min(w["day"] for w in work)):
        bill[r["day"]] += r["usd"]
    photos = defaultdict(int)
    for w in work:
        photos[w["day"]] += w["photos"]
    usd = defaultdict(float)
    for w in work:
        usd[w["variant"]] += bill[w["day"]] * w["photos"] / photos[w["day"]]
    return {v: round(x, 4) for v, x in usd.items()}


def options():
    spend = modal_spend()
    return {"sources": SOURCES, "modal": {"this_month_usd": spend, "limit_usd": MODAL_LIMIT_USD, "ok": spend < MODAL_LIMIT_USD},
            "destinations": DESTINATIONS}


def start(source, destination):
    if source not in SOURCES or destination not in DESTINATIONS:
        return {"refused": f"source must be one of {list(SOURCES)}, destination one of {list(DESTINATIONS)}"}
    if (source == "cj") != ("nayaglobal" in destination.split("+")):
        return {"refused": "source cj goes with destination nayaglobal+amazon_in_eshwar, and only with it"}
    if source == "cj" and not os.environ.get("CJ_API_KEY"):
        return {"refused": "source cj needs CJ_API_KEY in .env: the person makes it in their CJ account and types it in themselves"}
    spend = modal_spend()
    if spend >= MODAL_LIMIT_USD:
        return {"refused": f"Modal spend this month is ${spend}, at or over ${MODAL_LIMIT_USD}: ask Varun"}
    run = {"source": source, "destination": destination, "started": datetime.now().isoformat(timespec="seconds"), "modal_usd": spend}
    CURRENT.write_text(json.dumps(run))
    return run


def current():
    return json.loads(CURRENT.read_text()) if CURRENT.exists() else {}


def platform():
    return PLATFORMS.get(current().get("source"))


def check(sources=(), destination=None):
    # None when the current run allows it, else why not
    run = current()
    if not run:
        return "no run started: call run_options, ask Varun for the source and destination, then start_run"
    if sources and run["source"] not in sources:
        return f"this run sources from {run['source']}, not {' or '.join(sources)}"
    if destination and destination not in run["destination"].split("+"):
        return f"this run lists to {run['destination']}, not {destination}"
