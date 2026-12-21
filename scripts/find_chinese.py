import csv
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from harness import chinese


def main(folder="data/images", out="data/chinese"):
    folder, out = Path(folder), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    photos = sorted(folder.glob("*.jpg"))
    hits = 0
    with open(out / "chinese.csv", "w", newline="") as f:
        rows = csv.writer(f)
        rows.writerow(["photo", "pieces", "text", "boxes"])
        for n, path in enumerate(photos, 1):
            try:
                found = chinese.find(path)
            except Exception as e:
                print("skip", path.name, e)
                continue
            rows.writerow([path.name, len(found), " | ".join(x["text"] for x in found), [x["box"] for x in found]])
            if found:
                hits += 1
                img = Image.open(path).convert("RGB")
                w, h = img.size
                draw = ImageDraw.Draw(img)
                for x in found:
                    x0, y0, x1, y1 = x["box"]
                    draw.rectangle([x0 * w, y0 * h, x1 * w, y1 * h], outline="red", width=max(2, w // 300))
                img.save(out / path.name)
            if n % 50 == 0:
                print(f"{n}/{len(photos)} checked, {hits} with Chinese text")
    print(f"done: {hits} of {len(photos)} photos have Chinese text. Marked copies and chinese.csv are in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
