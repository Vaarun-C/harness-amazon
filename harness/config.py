import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and not line.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


_load()


def env(name):
    if not os.environ.get(name):
        raise RuntimeError(f"{name} is not set")
    return os.environ[name]
