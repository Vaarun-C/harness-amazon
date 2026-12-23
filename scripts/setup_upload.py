# Creates the image upload Lambda (upload_lambda/handler.py) and puts UPLOAD_URL and UPLOAD_KEY in .env.
# Run it again to deploy a changed handler.
import secrets

from deploy_lambda import ROOT, create, exists, save_env, update, zipped

NAME, BUCKET = "harness-image-upload", "alaiy-commerce-images-442426892291"
code = zipped({"handler.py": ROOT / "upload_lambda" / "handler.py"})

if exists(NAME):
    update(NAME, code, {})
    print("Updated", NAME)
else:
    key = secrets.token_urlsafe(32)
    url = create(NAME, code, [{"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": f"arn:aws:s3:::{BUCKET}/harness/*"}],
                 {"BUCKET": BUCKET, "UPLOAD_KEY": key}, memory=512, timeout=30, concurrency=50, arch="x86_64")
    save_env(UPLOAD_URL=url, UPLOAD_KEY=key)
    print("Created", url)
