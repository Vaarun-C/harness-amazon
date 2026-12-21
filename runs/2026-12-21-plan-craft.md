# Batch: craft and party supplies (BlueSailor), 21 Dec 2026

Terms (one kind each; no children's toys, nothing sharp): paint brush set, washi tape, gift bag, cake topper,
birthday banner, sketchbook.
Why: light, cheap to ship, rarely branded, many designs; party and craft kinds sell steadily on Amazon.in.

Keepa (next_batch, 21 Dec 2026), monthly units / best rank / median price: paint brush set 11,200 / 378 / Rs 155;
washi tape 1,050 / 6,409 / Rs 240; gift bag 4,900 / 39 / Rs 198; cake topper 3,350 / 995 / Rs 189;
birthday banner 4,650 / 2,957 / Rs 187; sketchbook 6,900 / 40 / Rs 197. No term skipped (min 1,000).

Result: 50 variants, 13 products. 8 bets saved with photo verdict, demand notes and a ready draft; 0 live yet
(see blocker). Queued:
- Foil washi tape gold, silver, rose gold (101000048416200001/2/3, ASP 380, 20 g, 15 mm x 5 m). Own white photo per colour
  as main, shared real group shots, drawn box image. Roll size 3.5 x 3.5 x 1.5 cm is estimated (flagged).
- Pastel linen bunting, 12 flags, 4 m (101000011059200001, ASP 493). Pack count 12 assumed (flagged).
- Kraft top-coil sketchbook 160 GSM 30 sheets, sizes A4 / 16K / A5 / A6 (101000057840000002/1/3/5, ASP 1,622 / 1,392 /
  1,067 / 720). Dimensions from the API; same main photo per size; price 4-8x competitors (flagged).
Drafts for all 8 are in scratchpad craft/bin/drafts.py; every one passes Amazon's preview except for the placeholder
image (preview with a stand-in photo was clean for the washi tapes; the others only complained that the stand-in
image did not match the title).

Blocker: list_bet failed at the S3 image upload, "aws login" session expired (botocore LoginRefreshRequired). Nothing
was sent to Amazon. After `aws login`, run `uv run python <scratchpad>/craft/bin/listall.py`.

Dropped, and why:
- Paint brush sets (9 variants, no options, differ only by price): "Pan wen bo" brand printed on the products and photos; Chinese promo photos.
- Washi tape Yaping (6 variants): YAPING brand on the tape photos, 2-4 photos each.
- Gift bag: 2 cardboard bags with 0 usable photos; 6 transparent PVC bags show Budweiser cans on the only own photo.
- Cake toppers (4 variants): one own photo per variant, the other photos show other colours alone (R6) and the own
  photos have inpaint smudges over the product; the hot-air balloon variant has one own photo. Dropped (needs hand work).
- Birthday banner candles (7 variants): candles, 1 kg, ASP about Rs 3,000, Chinese.
- Sketchbook 8K (ASP 2,393; skipped to avoid a fifth near-duplicate); kids' picture books (1 photo), "courtyard"
  A4 pad (supplier TOTOFISH brand on photos).

Lessons:
- Many variants share one product's photos: a variant's own photo is often only the first image; check the others
  show this colour/design before counting photos.
- Inpainting a watermark that sits on the product corner leaves a notch; a hand-patch looked worse than the smudge.
- next_batch of 6 terms took about 55 minutes with other batches running in parallel.
