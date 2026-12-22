import subprocess

from harness.config import ROOT


def cls(app, name):
    # a deployed class in whichever Modal account is logged in; the first use in a new account deploys it
    import modal
    try:
        return modal.Cls.from_name(app, name).hydrate()
    except modal.exception.NotFoundError:
        subprocess.run(["modal", "deploy", str(ROOT / "modal_apps" / f"{app.removeprefix('harness-')}.py")], check=True)
        return modal.Cls.from_name(app, name).hydrate()


def grouped(app, name, method, items, size=8):
    # one Modal call per group, not per item: container start-up and idle time cost more than the work itself
    f = getattr(cls(app, name)(), method)
    return [out for group in f.map([items[i:i + size] for i in range(0, len(items), size)]) for out in group]
