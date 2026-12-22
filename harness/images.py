# Adapted from Pradyun's listing_tools (alaiy-tech/ai-native-alaiy-commerce): prep_image, grid, contact_sheet,
# qa_mains and ai_image.
import re
import base64
import hashlib
import json
import mimetypes
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import cv2
import httpx
import numpy as np
from PIL import Image, ImageDraw

from . import remote
from .config import ROOT, env

WORK = ROOT / "work"
AI_LOG = ROOT / "logs" / "ai_image.jsonl"
BUCKET_REGION = "ap-south-1"
_session = None


def fetch(variant):
    folder = WORK / variant["id"]
    folder.mkdir(parents=True, exist_ok=True)
    urls = list(dict.fromkeys([variant.get("image")] + list(variant.get("images") or [])))
    paths = [folder / f"{i + 1:02d}.jpg" for i in range(len([u for u in urls if u]))]
    get = lambda pu: pu[0].exists() or pu[0].write_bytes(httpx.get(pu[1], timeout=60, follow_redirects=True).content)
    with ThreadPoolExecutor(8) as pool:  # one at a time took ~1.5 s a photo
        list(pool.map(get, zip(paths, [u for u in urls if u])))
    return [str(p) for p in paths]


def description_photos(variant, limit=12):
    """The supplier's description images (size tables, details), skipping shop banners' thumbnails."""
    urls = [u.split("?")[0] for u in re.findall(r'src="([^"]+)"', variant.get("description") or "")
            if "310x310" not in u and "gview" not in u][:limit]
    folder = WORK / variant["id"] / "description"
    folder.mkdir(parents=True, exist_ok=True)
    return fetch({"id": f"{variant['id']}/description", "images": urls})


def _rgb(path):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        im = Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im)
    return im.convert("RGB")


def sheet(paths, tile=400, out=None):
    cols = 4
    rows = (len(paths) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * tile, rows * tile), "white")
    draw = ImageDraw.Draw(canvas)
    for i, p in enumerate(paths):
        im = _rgb(p)
        im.thumbnail((tile - 10, tile - 30))
        x, y = (i % cols) * tile, (i // cols) * tile
        canvas.paste(im, (x + 5, y + 25))
        draw.text((x + 8, y + 5), f"{i + 1}  {Path(p).name}", fill="red")
    out = str(out or Path(paths[0]).parent / "sheet.jpg")
    canvas.save(out, quality=85)
    return out


def grid(path, step=0.05):
    im = _rgb(path)
    draw = ImageDraw.Draw(im)
    w, h = im.size
    for i in range(1, round(1 / step)):
        f = i * step
        strong = i % 2 == 0
        colour = (255, 0, 0) if strong else (255, 160, 160)
        draw.line([(f * w, 0), (f * w, h)], fill=colour, width=2 if strong else 1)
        draw.line([(0, f * h), (w, f * h)], fill=colour, width=2 if strong else 1)
        if strong:
            draw.text((f * w + 3, 3), f"{f:.1f}", fill="red")
            draw.text((3, f * h + 3), f"{f:.1f}", fill="red")
    out = str(Path(path).with_name(Path(path).stem + "_grid.jpg"))
    im.save(out, quality=85)
    return out


def is_white(path):
    a = np.asarray(_rgb(path))
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    return bool((border.min(axis=1) >= 235).mean() > 0.97)


def _px(box, w, h):
    return int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)


def _remove(im):
    global _session
    import onnxruntime
    from rembg import new_session, remove
    if not _session:
        opts = onnxruntime.SessionOptions()
        opts.intra_op_num_threads = 2  # parallel batches oversubscribed the Mac with one thread per core each
        _session = new_session("isnet-general-use", sess_opts=opts)
    return np.array(remove(im, session=_session, post_process_mask=True))


_masks = {}  # md5 of the RGB pixels -> product mask


def _mask_key(im):
    return hashlib.md5(np.asarray(im.convert("RGB")).tobytes()).hexdigest()


def prefetch_masks(paths):
    todo = {_mask_key(_rgb(p)): p for p in dict.fromkeys(paths)}
    todo = {k: p for k, p in todo.items() if k not in _masks}
    if not todo:
        return
    try:
        out = remote.grouped("harness-ocr", "Masker", "mask_many", [Path(p).read_bytes() for p in todo.values()])
        for k, (shape, bits) in zip(todo, out):
            _masks[k] = np.unpackbits(np.frombuffer(bits, np.uint8))[:shape[0] * shape[1]].reshape(shape).astype(bool)
    except Exception as e:
        print("Modal masks failed, removing backgrounds locally:", e)


def product_mask(im):
    key = _mask_key(im)
    if key not in _masks:
        _masks[key] = _remove(im)[:, :, 3] > 20
    return _masks[key]


def _cutout(im):
    rgba = _remove(im)
    solid = (rgba[:, :, 3] > 20).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    if n > 2:  # drop stray blobs (dimension text, arrows) unless big or inside the product's outline
        areas = stats[1:, cv2.CC_STAT_AREA]
        largest = int(np.argmax(areas)) + 1
        contours, _ = cv2.findContours((labels == largest).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hull = cv2.convexHull(np.vstack(contours))
        for i in range(1, n):
            cy, cx = np.argwhere(labels == i).mean(0)
            inside = cv2.pointPolygonTest(hull, (float(cx), float(cy)), False) >= 0
            if i != largest and areas[i - 1] < 0.15 * areas.max() and not inside:
                rgba[labels == i, 3] = 0
    ys, xs = np.where(rgba[:, :, 3] > 20)
    if not len(xs):
        raise ValueError("empty cutout")
    crop = Image.fromarray(rgba).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return Image.alpha_composite(Image.new("RGBA", crop.size, (255, 255, 255, 255)), crop).convert("RGB")


def _trim_white(a):
    h, w = a.shape[:2]
    mask = np.zeros((h + 2, w + 2), np.uint8)
    flood = a.copy()
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if a[y, x].min() >= 235:
            cv2.floodFill(flood, mask, (x, y), (255, 255, 255), (12,) * 3, (12,) * 3, 4 | cv2.FLOODFILL_FIXED_RANGE)
    background = mask[1:-1, 1:-1] > 0
    flood[background] = 255
    ys, xs = np.where(~background)
    if not len(xs):
        raise ValueError("nothing left after trim")
    return Image.fromarray(flood[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


def prep(src, out, mode="cutout", crop=None, inpaint=(), fill=0.85, size=1600):
    a = np.array(_rgb(src))
    h, w = a.shape[:2]
    if inpaint:
        mask = np.zeros((h, w), np.uint8)
        for box in inpaint:
            x0, y0, x1, y1 = _px(box, w, h)
            mask[y0:y1, x0:x1] = 255
        a = cv2.inpaint(a, mask, 7, cv2.INPAINT_TELEA)
    if crop:
        x0, y0, x1, y1 = _px(crop, w, h)
        a = a[y0:y1, x0:x1]
    product = _cutout(Image.fromarray(a)) if mode == "cutout" else _trim_white(a)
    scale = size * fill / max(product.size)
    product = product.resize((max(1, round(product.width * scale)), max(1, round(product.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGB", (size, size), "white")
    canvas.paste(product, ((size - product.width) // 2, (size - product.height) // 2))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=92, subsampling=0)
    c = np.array(canvas)
    border = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    return {"out": out, "upscale": round(scale, 2), "border_pure_white": bool((border == 255).all()),
            "warn": "enlarged over 2.5x: lower fill or crop less (R69)" if scale > 2.5 else ""}


def qa_main(path):
    a = np.asarray(_rgb(path).resize((400, 400)))
    issues = []
    corners = np.concatenate([a[:4, :4], a[:4, -4:], a[-4:, :4], a[-4:, -4:]]).reshape(-1, 3)
    if corners.min() < 250:
        issues.append("not_white")
    m = (a < 245).any(axis=2)
    if m.sum() < 50:
        return issues + ["empty"]
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    if y0 <= 1 or x0 <= 1 or y1 >= 398 or x1 >= 398:
        issues.append("cut_off")
    fw, fh = (x1 - x0) / 400, (y1 - y0) / 400
    if max(fw, fh) > 0.95:
        issues.append("tight")
    if max(fw, fh) < 0.45:
        issues.append("small")
    # judge the outline only: fill the silhouette so thin lines inside clear products don't count as ragged
    contours, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = cv2.drawContours(np.zeros(m.shape, np.uint8), contours, -1, 1, cv2.FILLED).astype(bool)
    opened = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    if (m & ~opened).sum() > 0.012 * m.sum():
        issues.append("ragged_edge")
    return issues


def _spent():
    if not AI_LOG.exists():
        return 0.0
    return sum(float((json.loads(l).get("usage") or {}).get("cost") or 0) for l in AI_LOG.read_text().splitlines() if l.strip())


def ai_edit(prompt, refs, out, model="google/gemini-3.1-flash-image"):
    cap = float(os.environ.get("AI_IMAGE_CAP_USD", "10"))
    spent = _spent()
    if spent + 0.08 > cap:
        raise RuntimeError(f"AI image spend cap: ${spent:.2f} of ${cap:.2f} used")
    data_url = lambda p: f"data:{mimetypes.guess_type(p)[0] or 'image/jpeg'};base64,{base64.b64encode(open(p, 'rb').read()).decode()}"
    content = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": data_url(r)}} for r in refs]
    reply = httpx.post("https://openrouter.ai/api/v1/chat/completions", timeout=240,
                       headers={"Authorization": "Bearer " + env("OPENROUTER_API_KEY")},
                       json={"model": model, "modalities": ["image", "text"], "messages": [{"role": "user", "content": content}]}).json()
    message = reply["choices"][0]["message"]
    url = next((i["image_url"]["url"] for i in message.get("images") or [] if i.get("image_url", {}).get("url", "").startswith("data:image")), None)
    AI_LOG.parent.mkdir(exist_ok=True)
    with AI_LOG.open("a") as f:
        f.write(json.dumps({"date": datetime.now().isoformat(timespec="seconds"), "model": model, "prompt": prompt,
                            "refs": refs, "out": out if url else None, "usage": reply.get("usage")}) + "\n")
    if not url:
        raise RuntimeError("no image in reply: " + str(message.get("content"))[:300])
    Path(out).write_bytes(base64.b64decode(url.split(",", 1)[1]))
    return {"out": out, "cost": (reply.get("usage") or {}).get("cost"), "spent": round(_spent(), 2)}


def upload(paths, days=7):
    import boto3
    s3 = boto3.client("s3", region_name=BUCKET_REGION)
    bucket = env("S3_BUCKET")
    urls = []
    for p in paths:
        key = f"harness/{hashlib.md5(Path(p).read_bytes()).hexdigest()}.jpg"  # same name for two photos would swap them
        s3.upload_file(p, bucket, key, ExtraArgs={"ContentType": "image/jpeg"})
        urls.append(s3.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=days * 86400))
    return urls
