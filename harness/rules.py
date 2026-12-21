import json
import re

from .config import ROOT

_PATTERNS = {k: re.compile(v, re.I) for k, v in json.loads((ROOT / "rules/excluded.json").read_text()).items()}
_PETS = _PATTERNS.pop("pets")


def text_reject(title):
    for name, pattern in _PATTERNS.items():
        if pattern.search(title) and not (name == "toys" and _PETS.search(title)):
            return name
    return None


def rules_text():
    return (ROOT / "rules/rules.md").read_text()
