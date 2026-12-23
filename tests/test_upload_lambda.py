import base64
import io

import pytest
from botocore.exceptions import ClientError

JPEG = b"\xff\xd8\xff\xe0photo"


@pytest.fixture
def call(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    monkeypatch.setenv("UPLOAD_KEY", "secret")
    monkeypatch.setenv("BUCKET", "b")
    from upload_lambda import handler
    stored = {}

    class S3:
        def put_object(self, Bucket, Key, Body, ContentType):
            stored[Key] = Body

        def get_object(self, Bucket, Key):
            if Key not in stored:
                raise ClientError({"Error": {"Code": "AccessDenied"}}, "GetObject")
            return {"Body": io.BytesIO(stored[Key])}

    monkeypatch.setattr(handler, "s3", S3())

    def send(method, path="/", data=b"", key="secret"):
        return handler.handler({"requestContext": {"http": {"method": method}, "domainName": "x.on.aws"}, "rawPath": path,
                                "headers": {"x-upload-key": key}, "body": base64.b64encode(data).decode(),
                                "isBase64Encoded": True}, None)
    send.stored = stored
    return send


def test_uploaded_photo_is_served_at_its_link(call):
    link = call("POST", data=JPEG)["body"]
    assert link.startswith("https://x.on.aws/")
    shown = call("GET", link.removeprefix("https://x.on.aws"), key="")
    assert base64.b64decode(shown["body"]) == JPEG and shown["headers"]["content-type"] == "image/jpeg"


@pytest.mark.parametrize("key", ["", "wrong", "é"])
def test_wrong_key_saves_nothing(call, key):
    assert call("POST", data=JPEG, key=key)["statusCode"] == 403 and not call.stored


def test_only_jpegs(call):
    assert call("POST", data=b"<html>")["statusCode"] == 400 and not call.stored


@pytest.mark.parametrize("path", ["/", "/../images/a.jpg", "/" + "0" * 32 + ".jpg"])
def test_other_paths_are_not_found(call, path):
    assert call("GET", path)["statusCode"] == 404
