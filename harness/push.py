import re

from . import amazon, bets, chinese, cj, images, nayaglobal, photos, price


def _key(options):
    # CJ and Nayaglobal order options differently: {"Color": "Red", "Size": "XL"} against {"Size": "XL", "Color": "Red"}
    return tuple(sorted(re.findall(r"\w+", " ".join(map(str, options.values())).lower())))


def variants(product_id):
    # every variant CJ has, each with its own photo cleaned: Nayaglobal takes a product whole, not only the ones we bet on
    found = cj.variants(product_id)
    own = [{**v, "images": []} for v in found]
    chinese.prefetch([p for v in own for p in images.fetch(v)])
    done = photos.for_product(own)
    return [v | {"photo": next(iter(done[v["id"]]["kept"]), None)} for v in found]


def listing(product, draft, photo_urls, variant_urls):
    return {"source_title": product[0]["title"], **draft, "images": photo_urls, "variants": [
        {"options": [str(x) for x in v["options"].values() if x], "image": variant_urls[v["id"]], "weight_kg": v["weight_kg"],
         **{f"{side}_cm": v["dimensions"][side] for side in ("length", "width", "height")}} for v in product]}


def send(product_id, draft, final, variant_photos):
    # Nayaglobal first: its reply has the ids and prices that Amazon needs. Safe to run again after a failure
    product = variants(product_id)
    own = {v["id"]: variant_photos.get(v["id"]) or v["photo"] for v in product}
    if missing := [v["id"] for v in product if not own[v["id"]]]:
        return {"refused": "these CJ variants have no clean photo: give one each in variant_photos, or drop the product", "variants": missing}
    paths = list(dict.fromkeys([*final, *own.values()]))
    url = dict(zip(paths, images.upload(paths)))
    try:
        reply = nayaglobal.add(listing(product, draft, [url[p] for p in final], {i: url[p] for i, p in own.items()}))
    except nayaglobal.Refused as e:
        return {"refused": e.error}
    return {"status": reply["status"], "product": reply["product"]}


def rekey(kept, product):
    # our variants under Nayaglobal's ids and prices, on CJ's weight; ones already on Amazon are left out
    theirs = {_key(v["options"]): v for v in product["variants"]}
    taken = {b["variant_id"] for b in bets.load()}
    ready, left_out = [], {}
    for v in kept:
        cj_id = v.get("cj_id", v["id"])
        new = theirs.get(_key(v["options"]), theirs.get(()))  # (): a product with a single variant has no options
        if not new:
            left_out[cj_id] = "Nayaglobal doesn't carry this variant"
        elif new["id"] in taken or amazon.listing(new["id"]):
            left_out[cj_id] = f"{new['id']} is already on Amazon or a bet"
        else:
            ready.append(v | {"id": new["id"], "product_id": product["id"], "price": new["price"], "on_nayaglobal": True,
                              "asp": price.asp(new["price"]["amount"], v["kg"]), "cj_id": cj_id,
                              "cj_product_id": v.get("cj_product_id", v["product_id"])})
    return ready, left_out
