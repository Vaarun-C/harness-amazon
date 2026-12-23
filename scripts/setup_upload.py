# Creates the image upload Lambda (upload_lambda/handler.py) and puts UPLOAD_URL and UPLOAD_KEY in .env.
# Needs an AWS sign-in with admin rights. Run it again to deploy a changed handler.
import io
import json
import os
import secrets
import sys
import time
import zipfile
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harness.config import ROOT

NAME, REGION, BUCKET = "harness-image-upload", "ap-south-1", "alaiy-commerce-images-442426892291"
LOG_GROUP = f"/aws/lambda/{NAME}"
aws = {s: boto3.client(s, region_name=REGION) for s in ("iam", "lambda", "logs", "sts")}
lam = aws["lambda"]


def code():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.write(ROOT / "upload_lambda" / "handler.py", "handler.py")
    return out.getvalue()


def create():
    account = aws["sts"].get_caller_identity()["Account"]
    key = os.environ.get("UPLOAD_KEY") or secrets.token_urlsafe(32)
    if not os.environ.get("UPLOAD_KEY"):
        save_env("UPLOAD_KEY", key)
    role = aws["iam"].create_role(RoleName=NAME, AssumeRolePolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]}))["Role"]["Arn"]
    aws["iam"].put_role_policy(RoleName=NAME, PolicyName=NAME, PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": f"arn:aws:s3:::{BUCKET}/harness/*"},
        {"Effect": "Allow", "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
         "Resource": f"arn:aws:logs:{REGION}:{account}:log-group:{LOG_GROUP}:*"}]}))
    aws["logs"].create_log_group(logGroupName=LOG_GROUP)
    aws["logs"].put_retention_policy(logGroupName=LOG_GROUP, retentionInDays=30)
    time.sleep(15)  # a new role takes a few seconds before Lambda can use it
    lam.create_function(FunctionName=NAME, Runtime="python3.12", Role=role, Handler="handler.handler", Code={"ZipFile": code()},
                        MemorySize=512, Timeout=30, Environment={"Variables": {"BUCKET": BUCKET, "UPLOAD_KEY": key}})
    lam.get_waiter("function_active_v2").wait(FunctionName=NAME)
    lam.put_function_concurrency(FunctionName=NAME, ReservedConcurrentExecutions=50)
    url = lam.create_function_url_config(FunctionName=NAME, AuthType="NONE")["FunctionUrl"]
    # a public URL needs both permissions
    lam.add_permission(FunctionName=NAME, StatementId="public-url", Action="lambda:InvokeFunctionUrl", Principal="*",
                       FunctionUrlAuthType="NONE")
    lam.add_permission(FunctionName=NAME, StatementId="public-invoke", Action="lambda:InvokeFunction", Principal="*",
                       InvokedViaFunctionUrl=True)
    save_env("UPLOAD_URL", url)
    return url


def save_env(name, value):
    path = ROOT / ".env"
    text = path.read_text()
    path.write_text(text + ("" if text.endswith("\n") else "\n") + f"{name}={value}\n")


try:
    lam.update_function_code(FunctionName=NAME, ZipFile=code())
    print("Updated", NAME)
except lam.exceptions.ResourceNotFoundException:
    print("Created", create())
