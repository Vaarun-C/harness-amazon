import re
from functools import cache

from PIL import Image

HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")


@cache
def _ocr():
    from rapidocr import RapidOCR
    return RapidOCR(params={"Global.log_level": "error"})


def read(path, min_score=0.7):
    w, h = Image.open(path).size
    out = _ocr()(str(path))
    found = []
    for text, score, box in zip(out.txts or (), out.scores or (), out.boxes if out.boxes is not None else ()):
        xs, ys = [p[0] for p in box], [p[1] for p in box]
        area = (max(xs) - min(xs)) * (max(ys) - min(ys)) / (w * h)
        if score >= min_score and not (len(text) <= 2 and area > 0.04):  # phantom 1-2 letter reads over the product
            found.append({"text": text, "score": round(float(score), 3), "han": bool(HAN.search(text)),
                          "box": [round(float(v), 3) for v in (min(xs) / w, min(ys) / h, max(xs) / w, max(ys) / h)]})
    return found


def find(path, min_score=0.7):
    return [{k: p[k] for k in ("text", "score", "box")} for p in read(path, min_score) if p["han"]]
