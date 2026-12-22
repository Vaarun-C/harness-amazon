import json
import subprocess
from datetime import datetime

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


def modal_spend():
    # this month's Modal cost for the whole workspace that eats credits or is billed (free storage and egress left out)
    out = subprocess.run(["modal", "billing", "summary", "--json"], capture_output=True, text=True, check=True).stdout
    bill = json.loads(out[out.index("{"):])
    free = sum(float(bill["adjustments"].get(k, 0)) for k in ("free_storage", "network_egress_allowance", "reservation_adjustment"))
    return round(float(bill["metered_cost"]) + free, 2)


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
