import json
import logging
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import date, timedelta

from mcp.server.mcpserver import MCPServer

import httpx

from harness import amazon, bets, chinese, claims, selection, drawn, funnel, images, judge, keepa, nayaglobal, photos, price, push, translate, usage, run, rules as rulebook
from harness.config import ROOT

logging.getLogger("httpx").setLevel(logging.WARNING)  # request URLs carry the Keepa key

mcp = MCPServer("bets")
SNAPSHOTS = ROOT / "snapshots"
LATEST = funnel.RUNS / "latest-cheap.json"


def _kept():
    return json.loads(LATEST.read_text())["kept"] if LATEST.exists() else []


def _variant(variant_id):
    return next((v for v in _kept() if v["id"] == variant_id), None)


@mcp.tool()
def cheap_funnel(queries: list[str], target: int = 5000) -> dict:
    """Pull variants from the run's source for search terms and drop those failing price, weight, banned kinds, brands or already bet."""
    result = funnel.cheap(queries, target, per_query=max(50, 2 * target // len(queries)), platform=run.platform())
    LATEST.write_text(json.dumps(result, ensure_ascii=False))
    return {"kept": len(result["kept"]), "dropped": result["dropped"], "file": str(LATEST)}


@mcp.tool()
def candidates(start: int = 0, count: int = 50) -> list[dict]:
    """Page through the last cheap_funnel's kept variants."""
    keys = ("id", "product_id", "title", "options", "asp", "kg", "check_logo", "weight_doubt", "category")
    return [{k: v.get(k) for k in keys} | {"photos": len(v["images"])} for v in _kept()[start:start + count]]


@mcp.tool()
def search_check(terms: list[str]) -> dict:
    """Page 1 of the run's source (Nayaglobal or CJ) per term: how many and their titles, to see a term finds the right kind of product before next_batch."""
    out = {}
    for t in terms:
        rows, more = funnel.search(t, 1, run.platform())
        out[t] = {"results": f"{len(rows)}{'+' if more else ''}", "titles": [r["title"][:90] for r in rows[:25]]}
    return out


@mcp.tool()
def run_options() -> dict:
    """First call of any harness work. The sources the harness can take products from, this month's Modal spend against
    the $30 limit, and the destinations it can list to. Show Varun the sources and ask which one, then the destinations
    and ask which one; stop if Modal is not ok."""
    return run.options()


@mcp.tool()
def start_run(source: str, destination: str) -> dict:
    """Start a run with the source and destination Varun chose (keys from run_options). Refused when Modal spend this
    month is $30 or more. Sourcing tools only read from this source and listing tools only send to this destination."""
    return run.start(source, destination)


@mcp.tool()
def selection_plan() -> dict:
    """What to source now, from rules/selection.json (edit that file to change course; no restart needed): kinds to
    focus on with their search terms and why, kinds to avoid, and the limits next_batch applies to each term."""
    return selection.plan()


@mcp.tool()
def next_batch(queries: list[str], size: int = 50, min_monthly: int = 1000) -> dict:
    """Skip terms that rules/selection.json avoids or whose buyers mostly want delivery within 2 days (Amazon's search
    reports in statistics/), then check each term's Amazon.in demand with Keepa and skip terms selling under min_monthly a month; share
    size across the rest; fetch the next untried variants from the run's source, price and filter them (fewer than 3 photos
    drops one), remember every one in the shared tried list, clean their photos (Chinese off the product rewritten in English,
    Chinese on the product drops the photo, recolour photos of another colour, upscale) and return terms, skipped and
    the surviving variants (`dearer` notes an ASP well above what shoppers paid on its term). Variants without options
    among siblings are dropped, and `auto_dropped` lists those whose photos show the supplier's brand or a size that
    makes the parcel 2 kg or more by volume. `shared_photos` marks a variant whose photos all also belong to another
    colour: look for a photo of its own colour or drop it."""
    if why := run.check(sources=run.PLATFORMS):
        return {"refused": why}
    checks = {q: selection.check(q) for q in queries}
    terms = {q: checks[q] if checks[q]["skip"] else checks[q] | _demand_facts(keepa.demand(q)) for q in queries}
    good = [q for q in queries if not checks[q]["skip"] and terms[q]["monthly_sold"] >= min_monthly]
    kept = funnel.next_batch(good, size, platform=run.platform()) if good else []
    return {"terms": terms, "skipped": {q: checks[q]["skip"] or f"sells under {min_monthly} a month" for q in queries if q not in good}} | _survivors(kept, checks)


@mcp.tool()
def sibling_batch(product_ids: list[str], size: int = 50) -> dict:
    """Like next_batch, for untried variants (other sizes, colours, sets) of products we already bet on: their live
    siblings' listing text and many of their images can be reused. held_by_another_laptop: products left out for now."""
    if why := run.check(sources=run.PLATFORMS):
        return {"refused": why}
    return _survivors(funnel.siblings(product_ids, size), {}) | {"held_by_another_laptop": claims.taken(product_ids)}


@mcp.tool()
def claims_now() -> list[dict]:
    """Which laptop and Claude account is working on which products (or SKUs being reworked), and when they free up if it stops."""
    return claims.current()


def _survivors(kept, checks):
    with bets.locked():
        known = {v["id"]: v for v in _kept()} | {v["id"]: v for v in kept}
        LATEST.write_text(json.dumps({"kept": list(known.values())}, ensure_ascii=False))
    variants, auto_dropped = _drop_branded(_with_photos(kept))
    shared = funnel.shared_photos(variants)
    variants = [v | {"dearer": selection.dearer(v["asp"], checks.get(v["term"])), "shared_photos": v["id"] in shared} for v in variants]
    return {"auto_dropped": auto_dropped, "variants": variants}


def _demand_facts(r):
    prices = sorted(r["prices"])
    return {"sellers": r["sellers"], "monthly_sold": r["monthly_sold"], "best_rank": r["best_rank"],
            "median_price": prices[len(prices) // 2] if prices else None}


def _with_photos(kept):
    with ThreadPoolExecutor(4) as pool:
        fetched = [p for ps in pool.map(images.fetch, kept) for p in ps]
    chinese.prefetch(fetched)  # one OCR pass on Modal for the whole batch
    by_product = {}
    for v in kept:
        by_product.setdefault(v["product_id"], []).append(v)
    with ThreadPoolExecutor(4) as pool:  # Modal calls dominate, so products overlap well
        done = {vid: r for rs in pool.map(photos.for_product, by_product.values()) for vid, r in rs.items()}
    out = []
    for v in kept:
        r = done[v["id"]]
        out.append({k: v.get(k) for k in ("id", "product_id", "title", "options", "asp", "kg", "check_logo", "weight_doubt", "term")}
                   | {"sheet": images.sheet(r["kept"], out=images.WORK / v["id"] / "sheet.jpg") if r["kept"] else None, "photos": r["kept"],
                      "already_white": [p for p in r["kept"] if images.is_white(p)], "dropped": r["dropped"],
                      "recoloured": r["recoloured"], "translated": r["translated"], "text": r["text"], "short": len(r["kept"]) < 4})
    english = translate.english([t for o in out for t in o["text"] if chinese.HAN.search(t)])
    for o in out:
        o["text"] = [f"{t} = {english[t]}" if t in english else t for t in o["text"]]
    return out


def _photo_kg(v):
    # a size printed on the photos ("61*40*9cm") that makes the parcel's volumetric weight too heavy; OCR often drops the
    # unit, and a unitless side of 300 or more is millimetres ("600*50*0.9" on a resistance band), so it is left to the eye
    sizes = [price.SIZE.search(t) for t in v["text"]]
    return max([price.chargeable_kg(0, price.option_dims({"t": m[0]})) for m in sizes if m and (m[4] or float(max(m.groups()[:3], key=float)) < 300)] or [0])


def _drop_branded(variants):
    # the supplier's brand, a shop watermark, or a protected brand ("drew", a Puma-like "Pomii") read off the photos
    branded = {v["id"] for v in variants if funnel.brand_on_photos(v["check_logo"], v["text"]) or rulebook.text_reject(" ".join(v["text"])) == "brand"}
    bulky = {v["id"] for v in variants if _photo_kg(v) >= price.MAX_KG}
    return [v for v in variants if v["id"] not in branded | bulky], {"brand_on_photos": sorted(branded), "size_on_photos_over_2kg": sorted(bulky)}


@mcp.tool()
def variant_photos(variant_id: str) -> dict:
    """Download a candidate's photos; returns their paths, one numbered collage to look at, and which are already on white."""
    paths = images.fetch(_variant(variant_id))
    return {"photos": paths, "sheet": images.sheet(paths), "already_white": [p for p in paths if images.is_white(p)]}


@mcp.tool()
def description_photos(variant_id: str) -> dict:
    """The supplier's description images (size table, measurements, details) as one numbered sheet to look at."""
    paths = images.description_photos(_variant(variant_id))
    return {"photos": paths, "sheet": images.sheet(paths, out=images.WORK / variant_id / "description_sheet.jpg") if paths else None}


@mcp.tool()
def photo_grid(path: str) -> str:
    """Draw a labelled grid over a photo to read crop and inpaint boxes as fractions."""
    return images.grid(path)


@mcp.tool()
def prep_photo(src: str, out: str, mode: str = "cutout", crop: list[float] | None = None,
               inpaint: list[list[float]] | None = None, fill: float = 0.85) -> dict:
    """Erase boxes, crop, then 'pad' a photo already on white or 'cutout' onto white. 1600x1600."""
    return images.prep(src, out, mode, crop, inpaint or [], fill)


@mcp.tool()
def size_photo(variant_id: str, photo: str, dims: list[float], width_cm: float, height_cm: float | None = None,
               crop: list[float] | None = None) -> str:
    """Draw a size image from a real photo: all dims (cm) on top, a width arrow under the product, and a height arrow
    beside it only when the photo is side-on. Use dimensions you checked (description, a photo's figures), not a guess."""
    (images.WORK / variant_id).mkdir(parents=True, exist_ok=True)
    return drawn.size_image(photo, images.WORK / variant_id / "size.jpg", dims, width_cm, height_cm, crop)


@mcp.tool()
def size_chart_photo(variant_id: str, photo: str, rows: list[list[str]], note: str = "", crop: list[float] | None = None) -> str:
    """Draw a size chart for clothing sold in sizes: the product above a table (rows[0] the header, e.g. Size, Chest,
    Back length, Pet weight), copied from the supplier's own size table, units converted (1 jin = 0.5 kg)."""
    return drawn.size_chart(photo, images.WORK / variant_id / "size_chart.jpg", rows, note, crop)


@mcp.tool()
def box_photo(variant_id: str, items: list[dict]) -> str:
    """Draw a "What's in the box" image: items are {photo, count, name, crop (optional)}, each cut out of a real photo."""
    (images.WORK / variant_id).mkdir(parents=True, exist_ok=True)
    return drawn.box_image(items, images.WORK / variant_id / "box.jpg")


@mcp.tool()
def features_photo(variant_id: str, items: list[dict]) -> str:
    """Draw a feature image: 2-4 rows of {photo, crop (optional), title, text}, each a close-up cropped from a real photo
    with a short caption. Only claims the photos or description back up."""
    (images.WORK / variant_id).mkdir(parents=True, exist_ok=True)
    return drawn.features_image(items, images.WORK / variant_id / "features.jpg")


@mcp.tool()
def steps_photo(variant_id: str, steps: list[dict], title: str = "How it works", shown_in: str | None = None) -> str:
    """Draw a how-it-works image: 2-4 numbered steps of {photo, crop (optional), text}, each cut from a real in-use photo
    with a short caption saying what the shopper does. Only steps the photos or description show. shown_in: the colour
    in the photos when it isn't this variant's (R97)."""
    (images.WORK / variant_id).mkdir(parents=True, exist_ok=True)
    return drawn.steps_image(steps, images.WORK / variant_id / "steps.jpg", title, shown_in)


@mcp.tool()
def inuse_photo(variant_id: str, photo: str, caption: str, crop: list[float] | None = None, shown_in: str | None = None) -> str:
    """Frame a real lifestyle (in-use) photo at 1600 px with a short caption under it. shown_in: the colour in the photo
    when it isn't this variant's (R97)."""
    (images.WORK / variant_id).mkdir(parents=True, exist_ok=True)
    n = len(list((images.WORK / variant_id).glob("inuse*.jpg"))) + 1
    return drawn.inuse_image(photo, images.WORK / variant_id / f"inuse{n}.jpg", caption, crop, shown_in)


@mcp.tool()
def make_family(variant_ids: list[str], parent_variant_id: str, parent_title: str, theme: str | None = None) -> dict:
    """Group live variants of one product at one price under an Amazon parent listing. The parent (no offer, its own
    SKU) copies parent_variant_id's text and images with parent_title (the title without the colour or size); every
    variant, the chosen one included, becomes a child. The theme is whichever of colour, size and style differ, or the
    one given (e.g. STYLE), when Amazon doesn't allow that mix for the product type."""
    items = {b["variant_id"]: b for b in bets.load()}
    family = [items.get(v) for v in variant_ids]
    if parent_variant_id not in variant_ids or not all(b and b.get("asin") for b in family):
        return {"refused": "every variant must be live, and the parent one of them"}
    if len({(b["product_id"], b["asp"]) for b in family}) > 1:
        return {"refused": "a family is one product at one price"}
    listings = {b["variant_id"]: amazon.listing(judge.sku(b)) for b in family}
    ptypes = {r["summaries"][0]["productType"] for r in listings.values()}
    theme = theme or amazon.variation_theme([r["attributes"] for r in listings.values()])
    if len(ptypes) > 1 or not theme:
        return {"refused": f"children need one product type ({sorted(ptypes)}) and a colour, size or style that differs"}
    ptype, base = ptypes.pop(), f"{family[0]['product_id']}-P{family[0]['asp']}"
    taken = {b.get("parent_sku") for v, b in items.items() if v not in variant_ids}
    parent_sku = next(s for s in (base, *(f"{base}-{n}" for n in range(2, 100))) if s not in taken)
    attrs = amazon.parent_attributes(listings[parent_variant_id]["attributes"], parent_title, theme)
    for preview in (True, False):
        reply = amazon.put_listing(parent_sku, ptype, attrs, preview, requirements="LISTING_PRODUCT_ONLY")
        if amazon.errors(reply):
            return {"refused": amazon.errors(reply)}
    children = {judge.sku(b): amazon.patch_listing(judge.sku(b), ptype, amazon.child_patches(parent_sku, theme)) for b in family}
    with bets.edit() as all_items:
        for v in variant_ids:
            bets.update(all_items, v, parent_sku=parent_sku, parent_from=parent_variant_id)
    return {"parent_sku": parent_sku, "theme": theme,
            "children": {s: amazon.errors(r) or r["status"] for s, r in children.items()}}


def _put_photos(bet, final, note):
    # replace the listing's images with final (main first) and drop slots past it; a family's parent shows the
    # images of the variant it was made from, so it follows that variant
    live = amazon.listing(judge.sku(bet))
    ptype = live["summaries"][0]["productType"]
    slot = lambda i: "main_product_image_locator" if i == 0 else f"other_product_image_locator_{i}"
    # images already on the listing keep their address: only new ones are uploaded (old local files may be gone)
    on_amazon = {p: live["attributes"][slot(i)][0]["media_location"] for i, p in enumerate(bet.get("photos") or [])
                 if slot(i) in live["attributes"]}
    new = [p for p in final if p not in on_amazon]
    uploaded = dict(zip(new, images.upload(new))) if new else {}
    urls = [on_amazon.get(p) or uploaded[p] for p in final]
    locator = lambda u: [{"media_location": u, "marketplace_id": amazon.IN}]
    patches = [{"op": "replace", "path": "/attributes/main_product_image_locator", "value": locator(urls[0])}]
    patches += [{"op": "replace", "path": f"/attributes/other_product_image_locator_{i}", "value": locator(u)} for i, u in enumerate(urls[1:], 1)]
    patches += [{"op": "delete", "path": f"/attributes/{k}", "value": [{"marketplace_id": amazon.IN}]}
                for k in live["attributes"] if k.startswith("other_product_image_locator_") and int(k.rsplit("_", 1)[1]) >= len(final)]
    skus = [judge.sku(bet)] + ([bet["parent_sku"]] if bet.get("parent_from") == bet["variant_id"] else [])
    replies = [amazon.patch_listing(s, ptype, patches) for s in skus]
    errors = [e for r in replies for e in amazon.errors(r)]
    if errors:
        return {"refused": errors}
    with bets.edit() as items:
        bets.update(items, bet["variant_id"], photos=final, product_type=ptype,
                    photo_notes=(bet.get("photo_notes") or "") + f" {note}")
    return {"images": len(final), "updated": skus}


def _live_bet(variant_id):
    bet = next((b for b in bets.load() if b["variant_id"] == variant_id), None)
    return bet if bet and bet.get("asin") else None


@mcp.tool()
def family_photo(parent_sku: str) -> str:
    """Draw one image of every option in a family: each child's main photo on white, labelled with its colour and
    size. Use it in place of a supplier group photo showing colours we don't sell (R99)."""
    children = sorted((b for b in bets.load() if b.get("parent_sku") == parent_sku), key=lambda b: b["n"])
    mains, labels = [], []
    for b in children:
        a = amazon.listing(judge.sku(b))["attributes"]
        main = images.WORK / b["variant_id"] / "main_live.jpg"  # the main on Amazon: old local files may be gone
        if not main.exists():
            main.parent.mkdir(parents=True, exist_ok=True)
            main.write_bytes(httpx.get(a["main_product_image_locator"][0]["media_location"], timeout=60, follow_redirects=True).content)
        mains.append(str(main))
        labels.append(" ".join(v for v in ((a.get(k) or [{}])[0].get("value") for k in ("color", "size", "style")) if v))
    out = images.WORK / parent_sku / "family.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    return drawn.family_image(mains, labels, out)


@mcp.tool()
def add_photos(variant_id: str, photos: list[str], notes: str) -> dict:
    """Add images to a bet that is already live on Amazon, after its current ones (up to 9 in all)."""
    bet = _live_bet(variant_id)
    if not bet:
        return {"refused": "not live on Amazon"}
    final = (bet["photos"] + [_keep(variant_id, len(bet["photos"]) + i, p) for i, p in enumerate(photos)])[:9]
    return _put_photos(bet, final, f"Added {len(final) - len(bet['photos'])} images: {notes}")


@mcp.tool()
def set_photos(variant_id: str, photos: list[str], notes: str) -> dict:
    """Replace all images of a live bet (main first, up to 9): to crop or drop an image. Its family's parent follows
    when the parent was made from this variant."""
    bet = _live_bet(variant_id)
    if not bet:
        return {"refused": "not live on Amazon"}
    return _put_photos(bet, [_keep(variant_id, i, p) for i, p in enumerate(photos[:9])], f"Images replaced: {notes}")


@mcp.tool()
def check_main(path: str) -> list[str]:
    """Automatic main-image check: empty list means it passes."""
    return images.qa_main(path)


@mcp.tool()
def ai_edit(prompt: str, refs: list[str], out: str) -> dict:
    """Paid AI image edit grounded on real photos (recolouring). Not implemented yet: needs OPENROUTER_API_KEY."""
    if not os.environ.get("OPENROUTER_API_KEY"):
        return {"refused": "not implemented yet: no OpenRouter key. Drop variants with no real photo of their colour."}
    return images.ai_edit(prompt, refs, out)


def _keep(variant_id, i, path):
    # images built in a scratch dir would be lost on reboot before list_bet uploads them
    if Path(path).resolve().is_relative_to(images.WORK.resolve()) or not Path(path).exists():
        return path
    dest = images.WORK / variant_id / "final" / f"{i + 1:02d}{Path(path).suffix}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(path, dest)
    return str(dest)


@mcp.tool()
def cj_variants(product_id: str) -> dict:
    """Every variant CJ has of a product, with its cleaned photo, weight (kg) and size (cm), and one sheet of the photos to
    look at. Nayaglobal takes a product with all its variants, so check them all before push_nayaglobal."""
    if why := run.check(sources=["cj"]):
        return {"refused": why}
    found = push.variants(product_id)
    shown = list(dict.fromkeys(v["photo"] for v in found if v["photo"]))
    return {"sheet": images.sheet(shown, out=images.WORK / product_id / "variants_sheet.jpg") if shown else None,
            "variants": [{k: v[k] for k in ("id", "options", "weight_kg", "dimensions", "photo")} for v in found]}


@mcp.tool()
def push_nayaglobal(product_id: str, listing: dict, photos: list[str], variant_photos: dict[str, str] | None = None) -> dict:
    """Put a new CJ product on Nayaglobal, where buyers see it, with its finished listing. Do this before save_photo_verdict. listing:
    title and description (no Amazon brand), bullet_points (3-5), search_keywords, attributes (name -> value); never a price.
    photos: the built images, main first. variant_photos: CJ variant id -> photo, only where cj_variants shows none or a
    bad one. Returns our variants under their Nayaglobal ids, with the ASP from Nayaglobal's price: use those ids from here on.
    Safe to run again. NEEDS_CHECKING means Nayaglobal already had it: drop it."""
    if why := run.check(sources=["cj"], destination="nayaglobal"):
        return {"refused": why}
    mine = lambda v: product_id in (v["product_id"], v.get("cj_product_id"))
    if not any(map(mine, _kept())):
        return {"refused": f"{product_id} is not in the last batch"}
    if issues := images.qa_main(photos[0]) if photos else ["no photos"]:
        return {"refused": "main image: " + ", ".join(issues)}
    if why := claims.refusal([product_id]):
        return {"refused": why}
    sent = push.send(product_id, listing, photos, variant_photos or {})
    if "refused" in sent:
        return sent
    with bets.locked():
        ready, left_out = push.rekey([v for v in _kept() if mine(v)], sent["product"])
        LATEST.write_text(json.dumps({"kept": [v for v in _kept() if not mine(v)] + ready}, ensure_ascii=False))
    claims.claim([sent["product"]["id"]])  # from here on it goes by Nayaglobal's id
    return {"status": sent["status"], "nayaglobal_product_id": sent["product"]["id"], "left_out": left_out,
            "variants": [{k: v[k] for k in ("id", "cj_id", "options", "asp", "kg")} for v in ready]}


@mcp.tool()
def save_photo_verdict(variant_id: str, photos: list[str], notes: str) -> dict:
    """Record that a variant passed the photo review, with its final images in order (main first). Adds a queued bet."""
    v = _variant(variant_id)
    if not v:
        return {"refused": f"{variant_id} is not in the last cheap_funnel run"}
    if v.get("on_nayaglobal") is False:
        return {"refused": "not on Nayaglobal yet: push_nayaglobal first, then use the id it returns"}
    if why := claims.refusal([v["product_id"]]):
        return {"refused": why}
    fields = {"photos": [_keep(variant_id, i, p) for i, p in enumerate(photos)], "photo_notes": notes}
    with bets.edit() as items:
        if not bets.add(items, {"variant_id": v["id"], "product_id": v["product_id"], "title": v["title"], "asp": v["asp"],
                                "kg": v["kg"], "weight_kg": v.get("weight_kg"), "category": v.get("category", {}).get("top", ""),
                                **({"cj_id": v["cj_id"]} if v.get("cj_id") else {}), **fields}):
            bets.update(items, v["id"], **fields)
    return {"queued": v["id"]}


@mcp.tool()
def demand(term: str) -> dict:
    """Keepa facts for a search term on Amazon.in: competing products, monthly units, best rank, prices. Slow: use once per product."""
    return keepa.demand(term)


@mcp.tool()
def save_demand(variant_ids: list[str], notes: str) -> dict:
    """Write the demand verdict and its reasons (sellers, monthly units, rank, our ASP vs theirs) into queued bets."""
    if why := claims.refusal({b.get("product_id", b["variant_id"]) for b in bets.load() if b["variant_id"] in variant_ids}):
        return {"refused": why}
    with bets.edit() as items:
        for vid in variant_ids:
            bets.update(items, vid, notes=notes)
    return {"saved": variant_ids}


@mcp.tool()
def check_bet(variant_ids: list[str], note: str) -> dict:
    """Flag bets for Varun to check on the tracker (estimated dimensions, weight or price doubt, near-duplicates, unsure
    pack count). Doesn't change the listing."""
    with bets.edit() as items:
        for vid in variant_ids:
            b = bets.update(items, vid)
            if b and note not in b.setdefault("checks", []):
                b["checks"].append(note)
    return {"flagged": variant_ids}


@mcp.tool()
def rules() -> str:
    """The team's listing rules. Read before judging photos or writing a listing."""
    return rulebook.rules_text()


@mcp.tool()
def product_type(keywords: str) -> str:
    """Amazon product type for a few keywords."""
    return amazon.product_type(keywords)


@mcp.tool()
def required_attributes(product_type: str) -> list[str]:
    """Attributes Amazon requires for this product type that list_bet does not fill: put them in the draft's extra."""
    filled = amazon.listing_attributes("x", {"title": "", "bullets": [], "description": "", "keywords": "", "hsn": "",
                                             "weight_g": 0}, "", 0, ["u"])
    return [a for a in amazon.required(product_type, filled) if a not in filled]


@mcp.tool()
def list_bet(variant_id: str, draft: dict) -> dict:
    """Publish a queued bet. draft: title, bullets (5), description, keywords, hsn, product_type, optional weight_g or
    package_cm ([l, w, h] packed: volumetric, only for placeholder weights), each with weight_source (the photo or size
    table it was read from; never an estimate), and
    extra (attribute name -> list of values, e.g. color, size, item_length_width_height), brand when the rule picks wrong. Runs Amazon's preview first."""
    if why := run.check(destination="amazon_in_eshwar"):
        return {"refused": why}
    items = bets.load()
    bet = next((b for b in items if b["variant_id"] == variant_id), None)
    if not bet or not bet.get("photos"):
        return {"refused": "no photo verdict saved"}
    if bet["state"] not in ("queued", "failed"):
        return {"refused": f"bet is already {bet['state']}"}
    if why := claims.refusal([bet["product_id"]]):
        return {"refused": why}
    if not bet.get("notes"):
        return {"refused": "no demand notes saved"}
    if not 900 <= len(draft["description"]) <= 1100:
        return {"refused": f"description is {len(draft['description'])} characters; R51 wants 900-1,100"}
    issues = images.qa_main(bet["photos"][0])
    if issues:
        return {"refused": "main image: " + ", ".join(issues)}
    supplied = nayaglobal.current(bet["product_id"], variant_id)
    if not supplied:
        with bets.edit() as items:
            bets.update(items, variant_id, state="failed", reason="gone from Nayaglobal")
        return {"state": "failed", "reason": "gone from Nayaglobal"}
    # R96: a weight read off the photos or size table (weight_g) beats Nayaglobal's, up or down; a packed size
    # (volumetric, for placeholder weights) only raises it. Either needs the image it was read from: never a guess.
    box = draft.get("package_cm")
    if (box or draft.get("weight_g")) and not draft.get("weight_source"):
        return {"refused": "weight_g or package_cm needs weight_source: the photo or size table it was read from (no guesses)"}
    if box:
        kg = round(max(bet["kg"], price.chargeable_kg(0, dict(zip(("length", "width", "height"), box)))), 3)
    else:
        kg = round(draft["weight_g"] / 1000, 3) if draft.get("weight_g") else bet["kg"]
    draft = {"weight_g": round((bet.get("weight_kg") or kg) * 1000)} | draft
    source = draft.get("weight_source", "")
    asp = price.asp(supplied["price"]["amount"], kg)
    # the tracker shows this override and lets Varun go back to Nayaglobal's figure (revert_price)
    override = {"supplier_kg": bet["kg"], "supplier_asp": price.asp(supplied["price"]["amount"], bet["kg"]),
                "checks": bet.get("checks", []) + [f"priced on {kg} kg ({'volumetric, packed ' + ' x '.join(map(str, box)) + ' cm' if box else 'weight'}, from {source}); Nayaglobal said {bet['kg']} kg"]} if kg != bet["kg"] else {}
    if asp >= price.MAX_ASP or kg >= price.MAX_KG:
        return {"refused": f"Rs {asp} at {kg} kg chargeable is over the Rs {price.MAX_ASP} / {price.MAX_KG} kg caps"}
    brand = draft.get("brand") or amazon.brand({"top": bet.get("category", "")}, bet["title"])
    attributes = amazon.listing_attributes(variant_id, draft, brand, asp, images.upload(bet["photos"]))
    errors = amazon.errors(amazon.put_listing(variant_id, draft["product_type"], attributes, preview=True))
    if errors:
        with bets.edit() as items:
            bets.update(items, variant_id, last_errors=errors)
        return {"errors": errors}
    errors = amazon.errors(amazon.put_listing(variant_id, draft["product_type"], attributes))
    state = "failed" if errors else "live"
    with bets.edit() as items:
        bets.update(items, variant_id, state=state, last_errors=errors, brand=brand, sku=variant_id, asp=asp, kg=kg, product_type=draft["product_type"], **override,
                    listed_title=draft["title"], live_on=date.today().isoformat(), claude_account=usage.account())
    return {"state": state, "errors": errors}


def _reprice(n, kg, note):
    bet = next((b for b in bets.load() if b["n"] == n), None)
    supplied = nayaglobal.current(bet["product_id"], bet["variant_id"])
    asp = price.asp(supplied["price"]["amount"], kg) if supplied else bet["supplier_asp"]
    ptype = bet.get("product_type") or ((amazon.listing(bet["sku"]) or {}).get("summaries") or [{}])[0].get("productType")
    offer = amazon.offer_attributes(asp)["purchasable_offer"]
    errors = amazon.errors(amazon.patch_listing(bet["sku"], ptype, [{"op": "replace", "path": "/attributes/purchasable_offer", "value": offer}]))
    if errors:
        return {"bet": n, "errors": errors}
    with bets.edit() as items:
        cur = next(b for b in items if b["n"] == n)
        keep = {} if cur.get("supplier_kg") else {"supplier_kg": cur["kg"], "supplier_asp": cur["asp"]}
        bets.update(items, cur["variant_id"], asp=asp, kg=kg, checks=cur.get("checks", []) + [note.format(asp=asp)], **keep)
    return {"bet": n, "asp": asp}


@mcp.tool()
def revert_price(bets_numbers: list[int]) -> list[dict]:
    """Put live bets back on the price from Nayaglobal's own weight, undoing a weight Claude estimated (Varun asks for
    this from the tracker's "Prices Claude changed" table)."""
    out = []
    for n in bets_numbers:
        bet = next((b for b in bets.load() if b["n"] == n), None)
        if not bet or not bet.get("supplier_kg"):
            out.append({"bet": n, "refused": "no price override to undo"})
            continue
        out.append(_reprice(n, bet["supplier_kg"], f"Varun put the price back on Nayaglobal's {bet['supplier_kg']} kg: Rs {{asp}}"))
        with bets.edit() as items:
            bets.update(items, bet["variant_id"], reverted_on=date.today().isoformat())
    return out


@mcp.tool()
def reprice(bets_numbers: list[int], weight_g: int, source: str) -> list[dict]:
    """Reprice live bets on a weight read off the photos or the description's size table (R96), up or down; source names
    the image it was read from (never an estimate). Shows under "Prices Claude changed" on the tracker, where Varun can revert it."""
    if why := run.check(destination="amazon_in_eshwar"):
        return [{"refused": why}]
    if not source.strip():
        return [{"refused": "source must name the photo or size table the weight was read from (no guesses)"}]
    kg = round(weight_g / 1000, 3)
    return [_reprice(n, kg, f"priced on {kg} kg ({source}): Rs {{asp}}") for n in bets_numbers]


@mcp.tool()
def enhance_candidates(limit: int = 100) -> list[dict]:
    """Listings in the account with visits but no orders in the last 30 days, most visited first. Claims them for
    this laptop, so ask only for as many as you will rework."""
    if why := run.check(sources=["eshwar_listings"]):
        return [{"refused": why}]
    end = date.today()
    sessions = amazon.traffic((end - timedelta(days=30)).isoformat(), end.isoformat())
    sold = {o["sku"] for o in amazon.orders_since((end - timedelta(days=30)).isoformat()) if o["status"] != "Canceled"}
    taken = {judge.sku(b) for b in bets.load()}
    visited = sorted((a for a, n in sessions.items() if n), key=lambda a: -sessions[a])
    skus = amazon.skus_for(visited[:limit * 2])
    rows = [{"sku": skus[a], "asin": a, "visits": sessions[a]} for a in visited if a in skus and skus[a] not in sold | taken]
    held = claims.taken([r["sku"] for r in rows])
    rows = [r for r in rows if r["sku"] not in held][:limit]
    mine = claims.claim([r["sku"] for r in rows])["mine"]
    return [r for r in rows if r["sku"] in mine]


@mcp.tool()
def enhance_bet(sku: str, product_type: str, patches: list[dict], notes: str) -> dict:
    """Rework an existing listing (any part). Saves a snapshot first, previews, then patches. Never change its brand (R94)."""
    if why := run.check(destination="amazon_in_eshwar"):
        return {"refused": why}
    if why := claims.refusal([sku]):
        return {"refused": why}
    SNAPSHOTS.mkdir(exist_ok=True)
    (SNAPSHOTS / f"{sku}-{date.today()}.json").write_text(json.dumps(amazon.listing(sku), ensure_ascii=False))
    errors = amazon.errors(amazon.patch_listing(sku, product_type, patches, preview=True))
    if errors:
        return {"errors": errors}
    errors = amazon.errors(amazon.patch_listing(sku, product_type, patches))
    with bets.edit() as items:
        bets.add(items, {"variant_id": sku, "sku": sku, "kind": "enhance", "notes": notes, "title": sku})
        bets.update(items, sku, state="failed" if errors else "live", live_on=date.today().isoformat(), last_errors=errors, claude_account=usage.account())
    return {"state": "failed" if errors else "live", "errors": errors}


@mcp.tool()
def bets_find(text: str) -> list[dict]:
    """Find bets by number, variant id, SKU, ASIN or title words."""
    return bets.find(bets.load(), text)


@mcp.tool()
def listing_costs() -> dict:
    """Saves on every bet its Claude tokens and USD (from the local Claude Code logs; for list_bet drafts, the output tokens
    per field: title, bullets, description, keywords, attributes) and its Modal USD (each day's bill split by the photos
    each variant sent). Call at the end of a working session, before nightly.py refreshes the tracker."""
    claude, modal = usage.by_variant(), run.modal_by_variant()
    with bets.edit() as items:
        for b in items:
            photos_id = b.get("cj_id", b["variant_id"])  # a CJ product's photos were cleaned before it had a Nayaglobal id
            if b["variant_id"] in claude or photos_id in modal:
                b["cost"] = claude.get(b["variant_id"], {}) | {"modal_usd": modal.get(photos_id)}
    costed = [b["cost"] for b in items if b.get("cost")]
    return {"bets_costed": len(costed), "claude_usd": round(sum(c.get("claude_usd", 0) for c in costed), 2),
            "modal_usd": round(sum(c["modal_usd"] or 0 for c in costed), 4)}


@mcp.tool()
def claude_usage() -> list[list]:
    """Claude tokens and USD per day from this folder's local Claude Code logs, as Sheet rows for the tracker's usage tab."""
    live = sum(b["state"] in judge.JUDGED for b in bets.load())
    rows = [["day", "requests", "usd", "cache_read_m", "cache_write_m", "output_m", "live_bets", "top_tools"]]
    for r in usage.report():
        t = r["tokens"]
        top = ", ".join(f"{k} {n}" for k, n in sorted(r["tools"].items(), key=lambda x: -x[1])[:5])
        rows.append([r["day"], r["requests"], r["usd"], round(t["cache_read"] / 1e6, 1),
                     round((t["cache_5m"] + t["cache_1h"]) / 1e6, 1), round(t["output"] / 1e6, 2), live, top])
    return rows


@mcp.tool()
def bets_summary() -> dict:
    """Counts by state, kind, category and the Claude account that listed them, and orders per day over the last 30 days against the 100/day goal."""
    return bets.summary(bets.load())


if __name__ == "__main__":
    mcp.run()
