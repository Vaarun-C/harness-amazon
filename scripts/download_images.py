import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from harness import nayaglobal

TERMS = ["pet bowl", "car organizer", "drawer organizer", "kitchen rack", "storage box", "wall hook", "bathroom shelf",
         "cat toy", "phone holder", "desk organizer", "lunch box", "laundry basket", "plant pot", "shoe rack"]


def save(url, path):
    if path.exists():
        return
    try:
        path.write_bytes(httpx.get(url, timeout=30, follow_redirects=True).raise_for_status().content)
    except httpx.HTTPError as e:
        print("skip", url, e)


def main(count=1000, out="data/images"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs, share = [], -(-count // len(TERMS))
    for term in TERMS:
        mine, page, more = [], 1, True
        while more and len(mine) < share:
            products, more = nayaglobal.search(term, page)
            page += 1
            for p in products:
                if len(mine) >= share:
                    break
                try:
                    product = nayaglobal.product(p["id"])
                except nayaglobal.Gone:
                    continue
                mine += [(url, out / f"{p['id']}_{i:02d}.jpg") for i, url in enumerate(product.get("images", []))]
        jobs += mine[:share]
        print(term, len(jobs))
    jobs = jobs[:count]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda j: save(*j), jobs))
    print(f"{len(list(out.glob('*.jpg')))} images in {out}")


if __name__ == "__main__":
    main(*(int(a) if a.isdigit() else a for a in sys.argv[1:]))
