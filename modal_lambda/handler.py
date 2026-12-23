# The harness's only way to Modal: this holds the Modal token, so laptops need just MODAL_URL and MODAL_KEY.
# Photos are too big for a Lambda request, so each job's input and output go through S3 as JSON.
import base64
import hmac
import json
import os
import re
import uuid
from datetime import UTC, datetime

import boto3
import modal
from botocore.config import Config

from harness.wire import pack, unpack

METHODS = {("harness-ocr", "Reader", "read_many"), ("harness-ocr", "Masker", "mask_many"),
           ("harness-upscale", "Upscaler", "upscale_many"), ("harness-translate", "Translator", "translate")}
APPS = {app for app, _, _ in METHODS}
FREE = ("Free Storage", "Network Egress Allowance", "Reservation Adjustment")
# the region's own address: links to the global one redirect while a bucket is new
s3 = boto3.client("s3", endpoint_url=f"https://s3.{os.environ['AWS_REGION']}.amazonaws.com", config=Config(signature_version="s3v4"))


def link(action, key):
    return s3.generate_presigned_url(action, Params={"Bucket": os.environ["BUCKET"], "Key": key}, ExpiresIn=900)


def spend():
    # this month's cost for the whole workspace that eats credits or is billed (free storage and egress left out)
    bill = modal.Workspace.from_context().billing.summary()
    return round(float(bill.metered_cost + sum(bill.adjustments.get(k, 0) for k in FREE)), 2)


def new_job(ask):
    job = uuid.uuid4().hex
    return 200, {"job": job, "put": link("put_object", job + ".in")}


def run_job(ask):
    target = (ask["app"], ask["cls"], ask["method"])
    if target not in METHODS or not re.fullmatch(r"[0-9a-f]{32}", ask["job"]):
        return 400, {"error": "unknown job"}
    usd, limit = spend(), float(os.environ["LIMIT_USD"])
    if usd >= limit:
        return 402, {"error": f"Modal spend this month is ${usd}, at or over ${limit:g}"}
    items = unpack(s3.get_object(Bucket=os.environ["BUCKET"], Key=ask["job"] + ".in")["Body"].read())
    try:
        out = getattr(modal.Cls.from_name(*target[:2])(), target[2]).remote(items)
    except modal.exception.NotFoundError:
        return 404, {"error": f"{target[0]} is not on this Modal account: run scripts/setup_modal.py"}
    s3.put_object(Bucket=os.environ["BUCKET"], Key=ask["job"] + ".out", Body=pack(out))
    return 200, {"get": link("get_object", ask["job"] + ".out")}


def status(ask):
    missing = []
    for app, cls, _ in sorted(METHODS):
        try:
            modal.Cls.from_name(app, cls).hydrate()
        except modal.exception.NotFoundError:
            missing.append(app)
    return 200, {"spend_usd": spend(), "missing_apps": sorted(set(missing))}


def costs(ask):
    start = datetime.fromisoformat(ask["start"]).replace(tzinfo=UTC)
    return 200, [{"day": r.interval_start.date().isoformat(), "usd": float(r.cost)}
                 for r in modal.Workspace.from_context().billing.report(start=start) if r.description in APPS]


ACTIONS = {"new_job": new_job, "run_job": run_job, "status": status, "spend": lambda ask: (200, {"spend_usd": spend()}), "costs": costs}


def handler(event, context):
    sent = event["headers"].get("x-modal-key", "")
    if not hmac.compare_digest(sent.encode(), os.environ["MODAL_KEY"].encode()):
        code, out = 403, {"error": "wrong key"}
    else:
        body = event.get("body") or "{}"
        ask = json.loads(base64.b64decode(body) if event.get("isBase64Encoded") else body)
        action = ACTIONS.get(ask.get("action"))
        code, out = action(ask) if action else (400, {"error": "unknown action"})
    return {"statusCode": code, "headers": {"content-type": "application/json"}, "body": json.dumps(out)}
