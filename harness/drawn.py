# Images drawn from real data for variants short of photos (R19/R31 size image, R70 slot 6 what's in the box).
# Claude gives the facts (checked dimensions, box contents); the script cuts the product out and draws.
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from . import images, recolour

SIZE = 1600


def _font(px):
    return ImageFont.load_default(size=px)


def accent(photo):
    (_, lab), *_ = recolour._parts(photo)[0]
    if math.hypot(lab[1], lab[2]) < recolour.NEUTRAL:
        return (70, 70, 70)
    lab = np.array([[[min(lab[0], 40), lab[1], lab[2]]]], np.float32)
    return tuple(int(v) for v in (np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)[0, 0], 0, 1) * 255).round())


def _cut(photo, crop=None):
    im = images._rgb(photo)
    if crop:
        im = im.crop(images._px(crop, *im.size))
    return images._trim_white(np.array(im))  # not the cutter: it loses clear plastic (R1)


def _fit(im, w, h):
    scale = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)


def _arrow(draw, a, b, colour, width=6, head=28):
    draw.line([a, b], fill=colour, width=width)
    for p, q in ((a, b), (b, a)):
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        draw.polygon([p, (p[0] + head * math.cos(ang + 0.4), p[1] + head * math.sin(ang + 0.4)),
                      (p[0] + head * math.cos(ang - 0.4), p[1] + head * math.sin(ang - 0.4))], fill=colour)


def _save(canvas, out):
    canvas.save(out, quality=92, subsampling=0)
    return str(out)


def dims_text(dims):
    return " x ".join(f"{d:g}" for d in dims) + " cm"


def size_image(photo, out, dims, width_cm, height_cm=None, crop=None):
    colour = accent(photo)
    product = _fit(_cut(photo, crop), SIZE * 0.6, SIZE * 0.55)
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((SIZE / 2, 120), dims_text(dims), fill=colour, font=_font(84), anchor="mm")
    x0, y0 = (SIZE - product.width) // 2 - (80 if height_cm else 0), 260 + (round(SIZE * 0.55) - product.height) // 2
    canvas.paste(product, (x0, y0))
    x1, y1 = x0 + product.width, y0 + product.height
    _arrow(draw, (x0, y1 + 70), (x1, y1 + 70), colour)
    draw.text(((x0 + x1) / 2, y1 + 150), f"{width_cm:g} cm", fill=colour, font=_font(64), anchor="mm")
    if height_cm:
        _arrow(draw, (x1 + 70, y0), (x1 + 70, y1), colour)
        draw.text((x1 + 110, (y0 + y1) / 2), f"{height_cm:g} cm", fill=colour, font=_font(64), anchor="lm")
    return _save(canvas, out)


def size_chart(photo, out, rows, note="", crop=None):
    """A size table under the product: rows[0] is the header, e.g. ["Size", "Chest", "Back length", "Pet weight"]."""
    colour = accent(photo)
    product = _fit(_cut(photo, crop), SIZE * 0.5, SIZE * 0.34)
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    canvas.paste(product, ((SIZE - product.width) // 2, 50 + (round(SIZE * 0.34) - product.height) // 2))
    top, step = SIZE * 0.4 + 150, min(110, (SIZE * 0.6 - 250) / len(rows))
    xs = [110 + (SIZE - 220) * (i + 0.5) / len(rows[0]) for i in range(len(rows[0]))]
    draw.text((SIZE / 2, top - 85), "Size chart", fill=colour, font=_font(64), anchor="mm")
    for r, row in enumerate(rows):
        y = top + r * step
        if r == 0:
            draw.rectangle([110, y - step / 2 + 8, SIZE - 110, y + step / 2 - 8], fill=colour)
        for x, cell in zip(xs, row):
            draw.text((x, y), str(cell), fill="white" if r == 0 else (30, 30, 30), font=_font(48), anchor="mm")
        draw.line([110, y + step / 2, SIZE - 110, y + step / 2], fill=(225, 225, 225), width=3)
    if note:
        draw.text((SIZE / 2, SIZE - 55), note, fill=(100, 100, 100), font=_font(38), anchor="mm")
    return _save(canvas, out)


def box_image(items, out):
    colour = accent(items[0]["photo"])
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((SIZE / 2, 110), "What's in the box", fill=colour, font=_font(84), anchor="mm")
    cols = 1 if len(items) == 1 else 2
    rows = math.ceil(len(items) / cols)
    tw, th = (SIZE - 120) / cols, (SIZE - 260) / rows
    for i, item in enumerate(items):
        left, top = 60 + (i % cols) * tw, 220 + (i // cols) * th
        im = _fit(_cut(item["photo"], item.get("crop")), tw * 0.8, th - 150)
        canvas.paste(im, (round(left + (tw - im.width) / 2), round(top + (th - 120 - im.height) / 2)))
        draw.text((left + tw / 2, top + th - 70), f"{item['count']} x {item['name']}", fill=colour, font=_font(58), anchor="mm")
    return _save(canvas, out)


def wrap(draw, text, font, width):
    lines = []
    for word in text.split():
        if lines and draw.textlength(lines[-1] + " " + word, font=font) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def features_image(items, out):
    colour = accent(items[0]["photo"])
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    rh = (SIZE - 80) / len(items)
    for i, item in enumerate(items):
        top, left = 40 + i * rh, i % 2 == 0
        im = _fit(_cut(item["photo"], item.get("crop")), 700, rh - 40)
        px = 70 if left else SIZE - 70 - im.width
        canvas.paste(im, (round(px), round(top + (rh - im.height) / 2)))
        tx = px + im.width + 60 if left else 70
        tw = SIZE - 70 - tx if left else px - 60 - 70
        lines = wrap(draw, item["text"], _font(46), tw)
        y = top + rh / 2 - (80 + 56 * len(lines)) / 2
        draw.text((tx, y), item["title"], fill=colour, font=_font(62))
        for n, line in enumerate(lines):
            draw.text((tx, y + 86 + 56 * n), line, fill=(90, 90, 90), font=_font(46))
    return _save(canvas, out)


def _shown_in(draw, colour, shown_in):
    if shown_in:
        draw.text((SIZE - 40, SIZE - 30), f"Shown in {shown_in}", fill=(120, 120, 120), font=_font(36), anchor="rd")


def steps_image(steps, out, title="How it works", shown_in=None):
    # R70 slot 2-3: numbered panels cut from real in-use photos, each with a short caption
    colour = accent(steps[0]["photo"])
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((SIZE / 2, 100), title, fill=colour, font=_font(84), anchor="mm")
    cols = 2 if len(steps) == 4 else len(steps)
    rows = math.ceil(len(steps) / cols)
    tw, th = (SIZE - 80) / cols, (SIZE - 200) / rows
    for i, step in enumerate(steps):
        left, top = 40 + (i % cols) * tw, 190 + (i // cols) * th
        w, h = round(tw - 40), round(th - 190)
        im = images._rgb(step["photo"])
        if step.get("crop"):
            im = im.crop(images._px(step["crop"], *im.size))
        canvas.paste(ImageOps.fit(im, (w, h), Image.LANCZOS), (round(left + 20), round(top)))
        cx, cy = left + 80, top + 60
        draw.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), fill=colour, outline="white", width=6)
        draw.text((cx, cy), str(i + 1), fill="white", font=_font(60), anchor="mm")
        for n, line in enumerate(wrap(draw, step["text"], _font(48), w)[:2]):
            draw.text((left + tw / 2, top + h + 55 + 58 * n), line, fill=(60, 60, 60), font=_font(48), anchor="mm")
    _shown_in(draw, colour, shown_in)
    return _save(canvas, out)


def inuse_image(photo, out, caption, crop=None, shown_in=None):
    # R70 slot 2-3: a real lifestyle photo, full width, with a one-line caption under it
    im = images._rgb(photo)
    if crop:
        im = im.crop(images._px(crop, *im.size))
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    canvas.paste(ImageOps.fit(im, (SIZE, SIZE - 200), Image.LANCZOS), (0, 0))
    for n, line in enumerate(wrap(draw, caption, _font(56), SIZE - 120)[:2]):
        draw.text((SIZE / 2, SIZE - 150 + 62 * n), line, fill=(60, 60, 60), font=_font(56), anchor="mm")
    _shown_in(draw, None, shown_in)
    return _save(canvas, out)


def family_image(mains, labels, out):
    # every option of a family side by side, each child's own main photo with its colour or size under it (R98)
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(canvas)
    cols = math.ceil(math.sqrt(len(mains)))
    rows = math.ceil(len(mains) / cols)
    tw, th = (SIZE - 80) / cols, (SIZE - 80) / rows
    font = _font(max(32, min(56, round(th / 9))))
    for i, (photo, label) in enumerate(zip(mains, labels)):
        left, top = 40 + (i % cols) * tw, 40 + (i // cols) * th
        im = _fit(images._trim_white(np.array(images._rgb(photo))), tw - 40, th - 110)
        canvas.paste(im, (round(left + (tw - im.width) / 2), round(top + (th - 90 - im.height) / 2)))
        draw.text((left + tw / 2, top + th - 50), label, fill=(60, 60, 60), font=font, anchor="mm")
    return _save(canvas, out)
