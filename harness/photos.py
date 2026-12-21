import hashlib
import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from . import chinese, images, recolour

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
    text = [x["text"] for x in pieces]
    han = [p for p in pieces if p["han"]]
    if len(han) >= MOSTLY_TEXT:
        return {"out": None, "why": "mostly text", "text": text}
    a = np.array(images._rgb(path))
    h, w = a.shape[:2]
    if han:
        product = images.product_mask(Image.fromarray(a))
        boxes = [images._px(p["box"], w, h) for p in han]
        on = [p["text"] for p, (x0, y0, x1, y1) in zip(han, boxes) if product[y0:y1, x0:x1].mean() > ON_PRODUCT]
        if on:
            return {"out": None, "why": "Chinese on the product: " + " | ".join(on), "text": text}
        mask = np.zeros((h, w), np.uint8)
        pad = max(4, w // 100)
        for x0, y0, x1, y1 in boxes:
            mask[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = 255
        a = cv2.inpaint(a, mask, 7, cv2.INPAINT_TELEA)
    Image.fromarray(a).save(out, quality=95)
    return {"out": str(out), "why": None, "text": text}


def clean(paths, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    done, by_hash = {}, {}
    for p in paths:
        key = hashlib.md5(Path(p).read_bytes()).hexdigest()[:12]
        if key not in by_hash:
            by_hash[key] = _clean_one(p, folder / f"{key}.jpg")
        done[p] = by_hash[key]
    upscale([r["out"] for r in by_hash.values() if r["out"]])
    return done


def for_product(variants):
    paths = {v["id"]: images.fetch(v) for v in variants}
    done = clean([p for ps in paths.values() for p in ps], images.WORK / variants[0]["product_id"] / "clean")
    colours = recolour.carriers({vid: ps[0] for vid, ps in paths.items()})
    out = {}
    for vid, ps in paths.items():
        kept, dropped, recoloured = [], [], []
        for i, p in enumerate(ps):
            r = done[p]
            shows = recolour.which(colours, r["out"]) if r["out"] and i and vid in colours else None
            if r["why"]:
                dropped.append({"photo": p, "why": r["why"]})
            elif shows is not None and recolour._dist(shows, colours[vid]) > recolour.TOL:
                new = recolour.recolour(r["out"], shows, colours[vid], images.WORK / vid / f"recoloured_{i + 1:02d}.jpg")
                if new:
                    kept.append(new)
                    recoloured.append(new)
                else:
                    dropped.append({"photo": p, "why": "shows another colour only"})
            else:
                kept.append(r["out"])
        text = list(dict.fromkeys(t for p in ps for t in done[p]["text"]))
        out[vid] = {"kept": kept, "dropped": dropped, "recoloured": recoloured, "text": text}
    return out
