import io
import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from . import chinese, images

MOSTLY_TEXT = 10  # Chinese text pieces; a product photo with banners has fewer
ON_PRODUCT = 0.3
SIZE = 1600


def _remote_upscale(jpgs):
    os.environ.setdefault("MODAL_PROFILE", "flex4bois")
    import modal
    return list(modal.Cls.from_name("harness-upscale", "Upscaler")().upscale.map(jpgs))


def upscale(paths):
    small = [p for p in paths if max(Image.open(p).size) < SIZE]
    if not small:
        return
    try:
        for p, jpg in zip(small, _remote_upscale([Path(p).read_bytes() for p in small])):
            Path(p).write_bytes(jpg)
    except Exception as e:
        print("Modal upscaler failed, resizing instead:", e)
        for p in small:
            im = Image.open(p).convert("RGB")
            scale = SIZE / max(im.size)
            im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS).save(p, quality=95)


def _clean_one(path, out):
    pieces = chinese.read(path)
    han = [p for p in pieces if p["han"]]
    if len(han) >= MOSTLY_TEXT:
        return {"why": "mostly text"}, pieces
    a = np.array(images._rgb(path))
    h, w = a.shape[:2]
    if han:
        product = images.product_mask(Image.fromarray(a))
        boxes = [images._px(p["box"], w, h) for p in han]
        on = [p["text"] for p, (x0, y0, x1, y1) in zip(han, boxes) if product[y0:y1, x0:x1].mean() > ON_PRODUCT]
        if on:
            return {"why": "Chinese on the product: " + " | ".join(on)}, pieces
        mask = np.zeros((h, w), np.uint8)
        pad = max(4, w // 100)
        for x0, y0, x1, y1 in boxes:
            mask[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = 255
        a = cv2.inpaint(a, mask, 7, cv2.INPAINT_TELEA)
    Image.fromarray(a).save(out, quality=95)
    return None, pieces


def clean(paths, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    kept, dropped, text = [], [], []
    for p in paths:
        out = str(folder / Path(p).name)
        drop, pieces = _clean_one(p, out)
        text += [x["text"] for x in pieces]
        if drop:
            dropped.append({"photo": str(p)} | drop)
        else:
            kept.append(out)
    upscale(kept)
    return {"kept": kept, "dropped": dropped, "text": list(dict.fromkeys(text))}
