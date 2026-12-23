import io
import json

import modal
import pytest

from harness import photos, remote, run


@pytest.fixture
def gateway(monkeypatch):
    # the real handler and the real harness client, with Modal and S3 faked
    for k, v in {"AWS_REGION": "ap-south-1", "AWS_DEFAULT_REGION": "ap-south-1", "MODAL_KEY": "secret", "MODAL_URL": "https://modal", "BUCKET": "b", "LIMIT_USD": "30"}.items():
        monkeypatch.setenv(k, v)
    from modal_lambda import handler
    files, seen = {}, []

    class S3:
        def generate_presigned_url(self, action, Params, ExpiresIn):
            return "https://s3/" + Params["Key"]

        def get_object(self, Bucket, Key):
            return {"Body": io.BytesIO(files[Key])}

        def put_object(self, Bucket, Key, Body):
            files[Key] = Body

    class Cls:
        def __getattr__(self, method):
            def call(items):
                seen.append((method, len(items)))
                return [((2, 3), b"mask of " + i) if method == "mask_many" else i + b"!" for i in items]
            return type("M", (), {"remote": staticmethod(call)})

    def answer(request):
        key = request.url.path.lstrip("/")
        if request.url.host == "s3":
            if request.method == "PUT":
                files[key] = request.read()
            return remote.httpx.Response(200, content=files[key])
        out = handler.handler({"headers": dict(request.headers), "body": request.read().decode()}, None)
        return remote.httpx.Response(out["statusCode"], text=out["body"])

    monkeypatch.setattr(handler, "s3", S3())
    monkeypatch.setattr(handler, "spend", lambda: 10.0)
    monkeypatch.setattr(modal.Cls, "from_name", lambda app, cls: Cls)
    monkeypatch.setattr(remote, "_client", lambda: remote.httpx.Client(transport=remote.httpx.MockTransport(answer)))
    return type("G", (), {"handler": handler, "seen": seen, "files": files})


def test_photos_come_back_in_order_in_groups_of_8(gateway):
    jpgs = [bytes([0xFF, n]) for n in range(20)]
    assert remote.grouped("harness-upscale", "Upscaler", "upscale_many", jpgs) == [j + b"!" for j in jpgs]
    assert sorted(n for _, n in gateway.seen) == [4, 8, 8]


def test_masks_keep_shape_and_bits(gateway):
    assert remote.grouped("harness-ocr", "Masker", "mask_many", [b"\x00a"]) == [[[2, 3], b"mask of \x00a"]]


def test_over_the_limit_nothing_runs_and_nothing_falls_back(gateway, monkeypatch, tmp_path):
    monkeypatch.setattr(gateway.handler, "spend", lambda: 30.0)
    from PIL import Image
    p = tmp_path / "a.jpg"
    Image.new("RGB", (100, 100)).save(p)
    before = p.read_bytes()
    monkeypatch.setattr(photos, "_remote_upscale", lambda jpgs: remote.grouped("harness-upscale", "Upscaler", "upscale_many", jpgs))
    with pytest.raises(remote.OverLimit):
        photos.upscale([str(p)])
    assert not gateway.seen and p.read_bytes() == before


def test_wrong_key_and_other_methods_are_refused(gateway, monkeypatch):
    with pytest.raises(RuntimeError, match="400"):
        remote.ask("run_job", job="0" * 32, app="other-app", cls="X", method="delete")
    monkeypatch.setenv("MODAL_KEY", "secret")
    bad = gateway.handler.handler({"headers": {"x-modal-key": "wrong"}, "body": json.dumps({"action": "new_job"})}, None)
    assert bad["statusCode"] == 403 and not gateway.seen


def test_links_use_the_regions_own_address(monkeypatch):
    for k, v in {"AWS_REGION": "ap-south-1", "AWS_DEFAULT_REGION": "ap-south-1", "BUCKET": "b", "AWS_ACCESS_KEY_ID": "x",
                 "AWS_SECRET_ACCESS_KEY": "x"}.items():
        monkeypatch.setenv(k, v)
    from modal_lambda import handler
    assert "s3.ap-south-1.amazonaws.com" in handler.link("put_object", "a.in")
