import re
from functools import cache

from PIL import Image

HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")


@cache
def _ocr():
    from rapidocr import RapidOCR
    return RapidOCR(params={"Global.log_level": "error"})


def find(path, min_score=0.5):
    """Chinese text on a photo: each piece's text, confidence and box as fractions (x0, y0, x1, y1)."""
    w, h = Image.open(path).size
    out = _ocr()(str(path))
    found = []
    for text, score, box in zip(out.txts or (), out.scores or (), out.boxes if out.boxes is not None else ()):
        if score >= min_score and HAN.search(text):
            xs, ys = [p[0] for p in box], [p[1] for p in box]
            found.append({"text": text, "score": round(float(score), 3),
                          "box": [round(float(v), 3) for v in (min(xs) / w, min(ys) / h, max(xs) / w, max(ys) / h)]})
    return found
