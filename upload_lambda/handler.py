import base64
import hashlib
import hmac
import os
import re

import boto3
from botocore.exceptions import ClientError

s3 = boto3.client("s3")


def reply(status, body, **extra):
    return {"statusCode": status, "headers": {"content-type": "text/plain"}, "body": body, **extra}


def save(event):
    sent = event["headers"].get("x-upload-key", "")
    if not hmac.compare_digest(sent.encode(), os.environ["UPLOAD_KEY"].encode()):
        return reply(403, "wrong key")
    body = event.get("body") or ""
    data = base64.b64decode(body) if event.get("isBase64Encoded") else body.encode()
    if not data.startswith(b"\xff\xd8\xff"):
        return reply(400, "not a JPEG")
    name = hashlib.md5(data).hexdigest() + ".jpg"  # same name for two photos would swap them
    s3.put_object(Bucket=os.environ["BUCKET"], Key="harness/" + name, Body=data, ContentType="image/jpeg")
    return reply(200, f"https://{event['requestContext']['domainName']}/{name}")


def show(event):
    name = event["rawPath"].lstrip("/")
    if not re.fullmatch(r"[0-9a-f]{32}\.jpg", name):
        return reply(404, "not found")
    try:
        data = s3.get_object(Bucket=os.environ["BUCKET"], Key="harness/" + name)["Body"].read()
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "AccessDenied"):  # S3 says AccessDenied for a missing key without list rights
            return reply(404, "not found")
        raise
    return reply(200, base64.b64encode(data).decode(), headers={"content-type": "image/jpeg"}, isBase64Encoded=True)


def handler(event, context):
    routes = {"POST": save, "GET": show}
    route = routes.get(event["requestContext"]["http"]["method"])
    return route(event) if route else reply(405, "POST or GET only")
