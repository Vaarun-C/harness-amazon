import json
import subprocess
from collections import defaultdict
from datetime import UTC, datetime

from harness.config import ROOT

# what the harness can already source from and list to; a run picks one of each (start_run)
SOURCES = {
    "nayaglobal": "Nayaglobal supplier catalogue: search terms, then filter, clean photos, demand check (next_batch)",
    "eshwar_listings": "Listings already in the Amazon.in account eshwar with visits but no orders, to rework (enhance_candidates)",
}
DESTINATIONS = {
    "amazon_in_eshwar": "Amazon.in, seller account eshwar: new listings, variation families, reworked listings",
}
MODAL_LIMIT_USD = 30
CURRENT = ROOT / "runs" / "current.json"
MODAL_WORK = ROOT / "runs" / "modal_work.jsonl"
APPS = ("harness-ocr", "harness-translate", "harness-upscale")


def modal_spend():
    # this month's Modal cost for the whole workspace that eats credits or is billed (free storage and egress left out)
    out = subprocess.run(["modal", "billing", "summary", "--json"], capture_output=True, text=True, check=True).stdout
    bill = json.loads(out[out.index("{"):])
    free = sum(float(bill["adjustments"].get(k, 0)) for k in ("free_storage", "network_egress_allowance", "reservation_adjustment"))
    return round(float(bill["metered_cost"]) + free, 2)


def log_modal_work(photos_by_variant):
    day = datetime.now(UTC).date().isoformat()  # Modal bills by UTC day
    with MODAL_WORK.open("a") as f:
        f.writelines(json.dumps({"day": day, "variant": v, "photos": n}) + "\n" for v, n in photos_by_variant.items() if n)


def modal_by_variant():
    # each day's harness app cost, split by the photos each variant sent to Modal that day
    work = [json.loads(l) for l in MODAL_WORK.read_text().splitlines()] if MODAL_WORK.exists() else []
    if not work:
        return {}
    out = subprocess.run(["modal", "billing", "report", "--start", min(w["day"] for w in work), "--json"],
                         capture_output=True, text=True, check=True).stdout
    bill = defaultdict(float)
    for r in json.loads(out[out.index("["):]):
        if r["description"] in APPS:
            bill[r["interval_start"][:10]] += float(r["cost"])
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
    spend = modal_spend()
    if spend >= MODAL_LIMIT_USD:
        return {"refused": f"Modal spend this month is ${spend}, at or over ${MODAL_LIMIT_USD}: ask Varun"}
    run = {"source": source, "destination": destination, "started": datetime.now().isoformat(timespec="seconds"), "modal_usd": spend}
    CURRENT.write_text(json.dumps(run))
    return run


def check(source=None, destination=None):
    # None when the current run allows it, else why not
    run = json.loads(CURRENT.read_text()) if CURRENT.exists() else {}
    if not run:
        return "no run started: call run_options, ask Varun for the source and destination, then start_run"
    if source and run["source"] != source:
        return f"this run sources from {run['source']}, not {source}"
    if destination and run["destination"] != destination:
        return f"this run lists to {run['destination']}, not {destination}"
