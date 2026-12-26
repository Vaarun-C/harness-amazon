# The harness's shared data in S3, one gzipped JSON file per name, each {id: {field: value}}. A save sends only changed fields;
# S3 refuses a write if someone else saved since we read, and then we merge again onto the newer copy.
import base64
import gzip
import hmac
import json
import os
import random
import time

import boto3
from botocore.exceptions import ClientError

NAMES = {"bets", "tried", "modal_work", "claims"}
CLAIM_HOURS = 12
CLASHES = {"PreconditionFailed", "ConditionalRequestConflict"}
s3 = boto3.client("s3")


def zipped(data):
    return gzip.compress(json.dumps(data, ensure_ascii=False).encode())


def unzip(data):
    return json.loads(gzip.decompress(data))


def stored(name):
    # a missing file is an error, not an empty one: scripts/setup_bets.py made them all
    got = s3.get_object(Bucket=os.environ["BUCKET"], Key=name + ".json.gz")
    return unzip(got["Body"].read()), got["ETag"]


def save(name, change):
    for attempt in range(12):
        data, etag = stored(name)
        out = change(data)
        try:
            s3.put_object(Bucket=os.environ["BUCKET"], Key=name + ".json.gz", Body=zipped(data), IfMatch=etag)
            return 200, out
        except ClientError as e:
            if e.response["Error"]["Code"] not in CLASHES:
                raise
            time.sleep(random.random() * 0.2 * (attempt + 1))
    return 409, {"error": "too many saves at once, nothing saved"}


def merge(name, changes):
    def change(data):
        for id, fields in changes.items():
            if name == "bets":  # numbers are given here, so two sessions can't take the same one
                fields = {k: v for k, v in fields.items() if k != "n"}
                if id not in data:
                    fields["n"] = max((b["n"] for b in data.values()), default=0) + 1
            data.setdefault(id, {}).update(fields)
        return {"saved": len(changes)}
    return save(name, change)


def claim(ids, who):
    def change(data):
        now = time.time()
        for id in [i for i, c in data.items() if c["until"] < now]:
            del data[id]
        for id in ids:
            data.setdefault(id, dict(who))
        for c in data.values():
            if c["laptop"] == who["laptop"]:  # still at work: everything it holds gets the full time again
                c["until"] = now + CLAIM_HOURS * 3600
        return {"mine": [i for i in ids if data[i]["laptop"] == who["laptop"]],
                "taken": {i: data[i] for i in ids if data[i]["laptop"] != who["laptop"]}}
    return save("claims", change)


def answer(ask):
    if ask.get("name") not in NAMES:
        return 400, {"error": "unknown name"}
    if ask["name"] == "tried" and ask.get("action") == "read" and not ask.get("claims"):
        return 400, {"error": "this laptop's harness is too old to source products next to others: git pull, then restart Claude Code"}
    if ask.get("action") == "read":
        return 200, stored(ask["name"])[0]
    if ask.get("action") == "merge":
        return merge(ask["name"], ask["changes"])
    if ask.get("action") == "claim" and ask["name"] == "claims":
        return claim(ask["ids"], ask["who"])
    return 400, {"error": "unknown action"}


def handler(event, context):
    sent = event["headers"].get("x-bets-key", "")
    if not hmac.compare_digest(sent.encode(), os.environ["BETS_KEY"].encode()):
        code, out = 403, {"error": "wrong key"}
    else:
        code, out = answer(unzip(base64.b64decode(event["body"])))
    body = base64.b64encode(zipped(out)).decode()
    return {"statusCode": code, "headers": {"content-type": "application/json", "content-encoding": "gzip"},
            "body": body, "isBase64Encoded": True}
