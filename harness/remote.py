import os
import subprocess

from harness.config import ROOT

APPS = (("harness-ocr", "Reader"), ("harness-upscale", "Upscaler"), ("harness-translate", "Translator"))


def deploy(app):
    # older workspaces default to the 2024.10 image builder, which this Modal client refuses
    env = {**os.environ, "MODAL_IMAGE_BUILDER_VERSION": "2025.06"}
    subprocess.run(["modal", "deploy", str(ROOT / "modal_apps" / f"{app.removeprefix('harness-')}.py")], check=True, env=env)


def cls(app, name):
    # a deployed class in whichever Modal account is logged in; the first use in a new account deploys it
    import modal
    try:
        return modal.Cls.from_name(app, name).hydrate()
    except modal.exception.NotFoundError:
        deploy(app)
        return modal.Cls.from_name(app, name).hydrate()


def deploy_missing():
    for app, name in APPS:
        cls(app, name)


def grouped(app, name, method, items, size=8):
    # one Modal call per group, not per item: container start-up and idle time cost more than the work itself
    f = getattr(cls(app, name)(), method)
    return [out for group in f.map([items[i:i + size] for i in range(0, len(items), size)]) for out in group]
