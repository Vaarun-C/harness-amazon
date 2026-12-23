# Shared by setup_upload.py and setup_modal.py: a Lambda with its own role, 30 days of logs and a public URL.
# Needs an AWS sign-in with admin rights.
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harness.config import ROOT

REGION = "ap-south-1"
aws = {s: boto3.client(s, region_name=REGION) for s in ("iam", "lambda", "logs", "s3", "sts")}
lam = aws["lambda"]


def zipped(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in files.items():
            z.write(path, name)
    return out.getvalue()


def create(name, code, statements, variables, memory, timeout, concurrency, arch):
    account, logs = aws["sts"].get_caller_identity()["Account"], f"/aws/lambda/{name}"
    role = aws["iam"].create_role(RoleName=name, AssumeRolePolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]}))["Role"]["Arn"]
    aws["iam"].put_role_policy(RoleName=name, PolicyName=name, PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [
        *statements, {"Effect": "Allow", "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
                      "Resource": f"arn:aws:logs:{REGION}:{account}:log-group:{logs}:*"}]}))
    aws["logs"].create_log_group(logGroupName=logs)
    aws["logs"].put_retention_policy(logGroupName=logs, retentionInDays=30)
    time.sleep(15)  # a new role takes a few seconds before Lambda can use it
    lam.create_function(FunctionName=name, Runtime="python3.12", Architectures=[arch], Role=role, Handler="handler.handler",
                        Code={"ZipFile": code}, MemorySize=memory, Timeout=timeout, Environment={"Variables": variables})
    lam.get_waiter("function_active_v2").wait(FunctionName=name)
    lam.put_function_concurrency(FunctionName=name, ReservedConcurrentExecutions=concurrency)
    url = lam.create_function_url_config(FunctionName=name, AuthType="NONE")["FunctionUrl"]
    # a public URL needs both permissions
    lam.add_permission(FunctionName=name, StatementId="public-url", Action="lambda:InvokeFunctionUrl", Principal="*",
                       FunctionUrlAuthType="NONE")
    lam.add_permission(FunctionName=name, StatementId="public-invoke", Action="lambda:InvokeFunction", Principal="*",
                       InvokedViaFunctionUrl=True)
    return url


def update(name, code, variables):
    now = lam.get_function_configuration(FunctionName=name)["Environment"]["Variables"]
    lam.update_function_code(FunctionName=name, ZipFile=code)
    lam.get_waiter("function_updated_v2").wait(FunctionName=name)
    lam.update_function_configuration(FunctionName=name, Environment={"Variables": now | variables})


def exists(name):
    try:
        return bool(lam.get_function(FunctionName=name))
    except lam.exceptions.ResourceNotFoundException:
        return False


def save_env(**values):
    path = ROOT / ".env"
    text = path.read_text()
    path.write_text(text + ("" if text.endswith("\n") else "\n") + "".join(f"{k}={v}\n" for k, v in values.items()))
