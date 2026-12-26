# Products (or SKUs being reworked) this laptop is working on, so that others leave them alone (bets_lambda/handler.py)
import socket
import time
import uuid

from . import bets, store, usage
from .config import ROOT

FILE = ROOT / ".laptop"


def laptop():
    # not the host name: two Macs can share one, and it changes with the network
    if not FILE.exists():
        with bets.locked():
            if not FILE.exists():
                FILE.write_text(uuid.uuid4().hex)
    return FILE.read_text()


def claim(ids):
    # {"mine": [...], "taken": {id: who holds it}}; also restarts the 12 hours of everything this laptop holds
    return store.claim(list(ids), laptop(), socket.gethostname(), usage.account()["name"])


def _held():
    return {i: c for i, c in store.read("claims").items() if c["until"] > time.time()}


def taken(ids):
    held, me = _held(), laptop()
    return {i: held[i] for i in ids if i in held and held[i]["laptop"] != me}


def refusal(ids):
    # None when this laptop may work on them all, else why not
    if others := claim(ids)["taken"]:
        return "another laptop is working on " + ", ".join(f"{i} ({c['account']} on {c['name']}, until {_clock(c['until'])})" for i, c in others.items())


def current():
    by_laptop, me = {}, laptop()
    for i, c in _held().items():
        row = by_laptop.setdefault(c["laptop"], {"account": c["account"], "laptop": c["name"], "this_laptop": c["laptop"] == me,
                                                 "free_at": _clock(c["until"]), "ids": []})
        row["ids"].append(i)
    return list(by_laptop.values())


def _clock(t):
    return time.strftime("%d %b %H:%M", time.localtime(t))
