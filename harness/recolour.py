# Pradyun's rules 14 and 16: find the part that carries the colour from the real photos, and recolour plain parts
# locally. The colour part is the one whose colour differs between sibling variants' own photos.
import cv2
import numpy as np
from PIL import Image

from . import images

TOL = 20  # Lab distance, lightness counted at half weight so shading stays inside
SINGLE = 0.6  # a variant's own photo shows one colour when its main colour covers this much
HUE = 1.0  # radians either side of the part's hue that still count as the part (shadows keep their hue)
NEUTRAL = 10  # Lab chroma below this is white, grey or black
PLAIN = 1.2  # mean change between neighbouring pixels: plain plastic ~0.8, marble print 1.5


def _lab(path):
    a = np.array(images._rgb(path))
    return a, cv2.cvtColor(a.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)


def _dist(lab, c):
    d = lab - c
    return np.sqrt((d[..., 0] * 0.5) ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)


def _parts(path, k=3):
    a, lab = _lab(path)
    px = lab[images.product_mask(Image.fromarray(a))]
    if len(px) < k:
        return [], False
    sample = px[::max(1, len(px) // 20000)]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.5)
    _, labels, centres = cv2.kmeans(sample, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(labels.ravel(), minlength=k) / len(labels)
    parts = sorted(((s, c) for s, c in zip(share, centres) if s > 0.1), key=lambda x: -x[0])
    one_colour = (_dist(px, parts[0][1]) < TOL).mean() >= SINGLE
    return parts, one_colour


def carriers(own):
    parts = {v: ps for v, (ps, one) in ((v, _parts(p)) for v, p in own.items()) if one}
    out = {}
    for v, ps in parts.items():
        others = [[c for _, c in qs] for w, qs in parts.items() if w != v]
        changed = [c for _, c in ps if any(all(_dist(c, o) > TOL for o in cs) for cs in others)]
        if changed:
            out[v] = changed[0]
    return out


def which(carriers, path):
    a, lab = _lab(path)
    mask = images.product_mask(Image.fromarray(a))
    total = max(1, mask.sum())
    colours = []  # one entry per distinct colour; siblings of the same colour count once
    for c in carriers.values():
        if all(_dist(c, k) > TOL for k in colours):
            colours.append(c)
    shares = [float((mask & (_dist(lab, c) < TOL)).sum() / total) for c in colours]
    shown = [i for i, s in enumerate(shares) if s >= 0.2]
    if len(shown) == 1 and all(s < 0.05 for i, s in enumerate(shares) if i != shown[0]):
        return colours[shown[0]]
    return None


def recolour(src, frm, to, out):
    a, lab = _lab(src)
    mask = images.product_mask(Image.fromarray(a))
    d = _dist(lab, frm)
    part = mask & (d < TOL)
    if min(np.hypot(frm[1], frm[2]), np.hypot(to[1], to[2])) < NEUTRAL:
        return None  # white, grey and black have no hue to turn: needs AI
    if part.sum() < 0.01 * mask.size or _dist(lab, cv2.GaussianBlur(lab, (7, 7), 0))[part].mean() > PLAIN:
        return None
    hf, ht = np.arctan2(frm[2], frm[1]), np.arctan2(to[2], to[1])
    cf, ct = np.hypot(frm[1], frm[2]), np.hypot(to[1], to[2])
    hue, chroma = np.arctan2(lab[..., 2], lab[..., 1]), np.hypot(lab[..., 1], lab[..., 2])
    dh = np.abs((hue - hf + np.pi) % (2 * np.pi) - np.pi)
    w = mask * np.clip((HUE - dh) / 0.4, 0, 1) * np.clip(chroma / (0.15 * cf) - 1, 0, 1)
    w = cv2.GaussianBlur(w.astype(np.float32), (5, 5), 0)[..., None]
    new = np.stack([lab[..., 0] + to[0] - frm[0], chroma * ct / cf * np.cos(hue + ht - hf),
                    chroma * ct / cf * np.sin(hue + ht - hf)], -1)
    rgb = cv2.cvtColor((lab * (1 - w) + new * w).astype(np.float32), cv2.COLOR_LAB2RGB)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).round().astype(np.uint8)).save(out, quality=95)
    return str(out)
