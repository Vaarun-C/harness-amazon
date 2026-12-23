# Points every laptop's harness at one Modal account: deploys the harness's apps there if it lacks them, then puts the
# token in the Lambda in front of Modal (modal_lambda/handler.py), creating it the first time.
# Run it to switch Modal accounts or to deploy a changed handler. A new token for the same account can also be typed
# straight into the Lambda's environment variables on AWS.
import os
import secrets
import subprocess
import tempfile
from getpass import getpass
from pathlib import Path

from deploy_lambda import REGION, ROOT, aws, create, exists, save_env, update, zipped

from harness.run import MODAL_LIMIT_USD

NAME = "harness-modal"
APPS = {"harness-ocr": "Reader", "harness-upscale": "Upscaler", "harness-translate": "Translator"}


def deploy_missing():
    import modal
    # older workspaces default to the 2024.10 image builder, which this Modal client refuses
    env = {**os.environ, "MODAL_IMAGE_BUILDER_VERSION": "2025.06"}
    for app, cls in APPS.items():
        try:
            modal.Cls.from_name(app, cls).hydrate()
        except modal.exception.NotFoundError:
            subprocess.run(["modal", "deploy", str(ROOT / "modal_apps" / f"{app.removeprefix('harness-')}.py")], check=True, env=env)


def code():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["uv", "pip", "install", "-q", "--target", tmp, "--python-platform", "aarch64-manylinux2014",
                        "--python-version", "3.12", "--only-binary", ":all:", "modal==1.7.1"], check=True)
        files = {str(p.relative_to(tmp)): p for p in Path(tmp).rglob("*") if p.is_file()}
        return zipped(files | {"handler.py": ROOT / "modal_lambda" / "handler.py", "harness/wire.py": ROOT / "harness" / "wire.py"})


def create_bucket(name):
    aws["s3"].create_bucket(Bucket=name, CreateBucketConfiguration={"LocationConstraint": REGION})
    aws["s3"].put_bucket_lifecycle_configuration(Bucket=name, LifecycleConfiguration={"Rules": [
        {"ID": "one-day", "Status": "Enabled", "Filter": {}, "Expiration": {"Days": 1}}]})


if __name__ == "__main__":
    for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ[k] = os.environ.get(k) or getpass(f"{k}: ")
    token = {k: os.environ[k] for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")}
    deploy_missing()
    if exists(NAME):
        update(NAME, code(), token)
        print("Updated", NAME)
    else:
        bucket = f"{NAME}-jobs-{aws['sts'].get_caller_identity()['Account']}"
        create_bucket(bucket)
        key = secrets.token_urlsafe(32)
        url = create(NAME, code(), [{"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": f"arn:aws:s3:::{bucket}/*"}],
                     token | {"BUCKET": bucket, "MODAL_KEY": key, "LIMIT_USD": str(MODAL_LIMIT_USD)},
                     memory=1024, timeout=900, concurrency=20, arch="arm64")
        save_env(MODAL_URL=url, MODAL_KEY=key)
        print("Created", url)
