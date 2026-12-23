import hashlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from . import chinese, drawn, images, recolour, remote, run, translate

ON_PRODUCT = 0.3
SIZE = 1600


def _remote_upscale(jpgs):
    return remote.grouped("harness-upscale", "Upscaler", "upscale_many", jpgs)


def upscale(paths):
    small = [p for p in paths if max(Image.open(p).size) < SIZE]
    if not small:
        return
    try:
        for p, jpg in zip(small, _remote_upscale([Path(p).read_bytes() for p in small])):
            Path(p).write_bytes(jpg)
    except remote.OverLimit:
        raise
    except Exception as e:
        print("Modal upscaler failed, resizing instead:", e)
        for p in small:
            im = Image.open(p).convert("RGB")
            scale = SIZE / max(im.size)
            im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS).save(p, quality=95)


def _ink(before, after):
    # the text's colour: the pixels that differ most from the painted-out background
    d = np.linalg.norm(before.astype(int) - after.astype(int), axis=2).ravel()
    return tuple(int(v) for v in np.median(before.reshape(-1, 3)[d >= np.percentile(d, 85)], axis=0))


def _write(im, box, text, ink):
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(im)
    for size in range(max(10, int((y1 - y0) * 0.8)), 9, -1):
        font = drawn._font(size)
        lines = drawn.wrap(draw, text, font, x1 - x0)
        if len(lines) * size * 1.15 <= y1 - y0 and max(draw.textlength(l, font=font) for l in lines) <= x1 - x0:
            break
    draw.multiline_text(((x0 + x1) / 2, (y0 + y1) / 2), "\n".join(lines), fill=ink, font=font, anchor="mm", align="center")


def _clean_one(path, out):
    pieces = chinese.read(path)
    text = [x["text"] for x in pieces]
    han = [p for p in pieces if p["han"]]
    a = np.array(images._rgb(path))
    h, w = a.shape[:2]
    if not han:
        Image.fromarray(a).save(out, quality=95)
        return {"out": str(out), "why": None, "text": text}
    product = images.product_mask(Image.fromarray(a))
    boxes = [images._px(p["box"], w, h) for p in han]
    on = [p["text"] for p, (x0, y0, x1, y1) in zip(han, boxes) if product[y0:y1, x0:x1].mean() > ON_PRODUCT]
    if on:
        return {"out": None, "why": "Chinese on the product: " + " | ".join(on), "text": text}
    mask = np.zeros((h, w), np.uint8)
    pad = max(4, w // 100)
    for x0, y0, x1, y1 in boxes:
        mask[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = 255
    clean = cv2.inpaint(a, mask, 7, cv2.INPAINT_TELEA)
    english = translate.english([p["text"] for p in han])
    plain = str(out).replace(".jpg", "_plain.jpg")  # for main images, which carry no text (R44)
    Image.fromarray(clean).save(plain, quality=95)
    im = Image.fromarray(clean)
    for p, (x0, y0, x1, y1) in zip(han, boxes):
        words = english[p["text"]].strip().rstrip("。.")
        _write(im, (x0, y0, x1, y1), words[:1].upper() + words[1:], _ink(a[y0:y1, x0:x1], clean[y0:y1, x0:x1]))
    im.save(out, quality=95)
    return {"out": str(out), "why": None, "text": text, "plain": plain}


def clean(paths, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    chinese.prefetch(paths)
    han = {p: [x["text"] for x in chinese.read(p) if x["han"]] for p in paths}
    translate.english([t for ts in han.values() for t in ts])
    images.prefetch_masks([p for p, ts in han.items() if ts])
    done, by_hash = {}, {}
    for p in paths:
        key = hashlib.md5(Path(p).read_bytes()).hexdigest()[:12]
        if key not in by_hash:
            by_hash[key] = _clean_one(p, folder / f"{key}.jpg")
        done[p] = by_hash[key]
    upscale([x for r in by_hash.values() for x in (r["out"], r.get("plain")) if x])
    return done


def for_product(variants):
    paths = {v["id"]: images.fetch(v) for v in variants}
    done = clean([p for ps in paths.values() for p in ps], images.WORK / variants[0]["product_id"] / "clean")
    run.log_modal_work({vid: len(ps) for vid, ps in paths.items()})
    images.prefetch_masks([ps[0] for ps in paths.values()] + [r["out"] for r in done.values() if r["out"]])
    colours = recolour.carriers({vid: ps[0] for vid, ps in paths.items()})
    out = {}
    for vid, ps in paths.items():
        kept, dropped, recoloured, translated = [], [], [], []
        for i, p in enumerate(ps):
            r = done[p]
            if not i and r.get("plain"):
                r = r | {"out": r["plain"], "plain": None}
            elif r.get("plain"):
                translated.append(r["out"])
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
        out[vid] = {"kept": kept, "dropped": dropped, "recoloured": recoloured, "translated": translated, "text": text}
    return out
