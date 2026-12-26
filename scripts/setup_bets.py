# Creates the shared bets store: an S3 bucket that keeps old versions for 90 days, filled from bets.json, runs/tried.json
# and runs/modal_work.jsonl, and the Lambda in front of it (bets_lambda/handler.py). Puts BETS_URL and BETS_KEY in .env.
# Run it again to deploy a changed handler; that never touches the data.
import gzip
import json
import secrets
from collections import defaultdict

from deploy_lambda import REGION, ROOT, aws, create, exists, save_env, update, zipped

NAME = "harness-bets"


def from_files(root=ROOT):
    bets = json.loads((root / "bets.json").read_text())
    tried = json.loads((root / "runs" / "tried.json").read_text())
    work = defaultdict(lambda: defaultdict(int))
    for line in (root / "runs" / "modal_work.jsonl").read_text().splitlines():
        w = json.loads(line)
        work[w["day"]][w["variant"]] += w["photos"]
    return {"bets": {b["variant_id"]: b for b in bets}, "tried": tried | {"products": dict.fromkeys(tried["products"], 1)},
            "modal_work": {day: {"day": day, "photos": photos} for day, photos in work.items()}}


def create_bucket(name):
    s3 = aws["s3"]
    s3.create_bucket(Bucket=name, CreateBucketConfiguration={"LocationConstraint": REGION})
    s3.put_bucket_versioning(Bucket=name, VersioningConfiguration={"Status": "Enabled"})
    s3.put_bucket_lifecycle_configuration(Bucket=name, LifecycleConfiguration={"Rules": [
        {"ID": "old-versions-90-days", "Status": "Enabled", "Filter": {}, "NoncurrentVersionExpiration": {"NoncurrentDays": 90}}]})
    for key, data in from_files().items():
        s3.put_object(Bucket=name, Key=key + ".json.gz", Body=gzip.compress(json.dumps(data, ensure_ascii=False).encode()))


def add_claims(bucket):
    # claims came after the other files; never replaces one that is there
    try:
        aws["s3"].put_object(Bucket=bucket, Key="claims.json.gz", Body=gzip.compress(b"{}"), IfNoneMatch="*")
    except aws["s3"].exceptions.ClientError as e:
        if e.response["Error"]["Code"] != "PreconditionFailed":
            raise


if __name__ == "__main__":
    bucket = f"{NAME}-{aws['sts'].get_caller_identity()['Account']}"
    code = zipped({"handler.py": ROOT / "bets_lambda" / "handler.py"})
    if exists(NAME):
        add_claims(bucket)
        update(NAME, code, {})
        print("Updated", NAME)
    else:
        create_bucket(bucket)
        add_claims(bucket)
        key = secrets.token_urlsafe(32)
        url = create(NAME, code, [{"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": f"arn:aws:s3:::{bucket}/*"}],
                     {"BUCKET": bucket, "BETS_KEY": key}, memory=1024, timeout=60, concurrency=20, arch="arm64")
        save_env(BETS_URL=url, BETS_KEY=key)
        print("Created", url)
