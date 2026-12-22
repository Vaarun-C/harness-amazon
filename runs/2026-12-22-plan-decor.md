# Batch: home decor and party (BlueSailor), 22 Dec 2026 (round 3)

Kinds picked: light, non-electric, no glass, big on Amazon.in. Nayaglobal's earlier plans (washi tape, gift bag, cake topper,
birthday banner, bunting) are not repeated. 33 terms went through `search_check` in four calls (some calls hit 429s).

## Kept after search_check (titles mostly the right kind, 10 or more results)
- artificial flower (50+): stems, bouquets, heads, pampas, hydrangea.
- adhesive wall hook (49+): transparent strong adhesive hooks, nearly all hooks.
- party balloons (50+): latex and foil balloons, balloon chains, accessories.
- foil balloon (50+): heart/star/letter/number foil balloons (a second kind from latex).
- 3D wall sticker (50+): self-adhesive foam brick and marble panels, butterfly stickers.
- mirror wall sticker (50+): acrylic or PET self-adhesive mirror sheets and tiles.
- table runner (44): runners, placemats, table mats.
- disposable tablecloth (49+): PEVA rectangular, round and party tablecloths.

## Dropped after search_check
- artificial plant: same results as artificial flower (near-duplicate term).
- photo frame, picture frame, wall hook, wall shelf, wall hanging decoration: titles are adhesive picture hooks, repeats adhesive wall hook.
- cushion cover, pillow cover: disposable toilet covers, watch boxes, motorbike seat covers.
- curtain tie back (5), tassel garland (1), macrame wall hanging (0), macrame (5, craft rope), door torana (0), rangoli stencil/rangoli (0),
  faux greenery vine (0), hanging paper fan (3), photo wall clip (5), fridge magnet (1), pampas grass (5), hanging flower ball (7): under 10 results.
- pom pom: plastic gears and bag buckles. paper garland (13): Christmas and DIY paper flowers. paper flower: flower-shop packaging paper.
- wind chime: half DIY bell parts, solar lights, baby toys. curtain hook: curtain track parts. candle holder: trays, LED candles.
- wall decor hanging (11): mixed wall clock, posters. door mat, tablecloth (plain): bathroom mats / merged into the disposable tablecloth term.
- hanging basket: kitchen storage. wreath: Christmas berries and flower heads. artificial grass: lawn turf and flower heads.

## Result (one next_batch, 8 terms, 56 variants returned)
Keepa (monthly units / best rank / median price): adhesive wall hook 35,600 / 4 / Rs 149; party balloons 10,050 / 4,810 / Rs 179;
artificial flower 9,700 / 341 / Rs 257; table runner 6,700 / 186 / Rs 298; mirror wall sticker 6,250 / 255 / Rs 249;
foil balloon 6,450 / 8,799 / Rs 179; 3D wall sticker 2,550 / 36 (own demand call). Disposable tablecloth 200: skipped (under 1,000).
Variants per term: table runner 14, adhesive wall hook 13, artificial flower 8, party balloons 7, foil balloon 7, 3D wall sticker 7, mirror wall sticker 0 (all rejected by the filters).

Live (19): 12 adhesive screw stickers (rod 6-16 mm x pad 5.6 / 6.6 cm, STORAGE_HOOK) and 7 3D brick wall stickers (5 colour sheets 77 x 70 cm,
2 white rolls 70 cm x 3 m / 10 m, WALLPAPER; unit_count must be "square metre").
Queued, not live (6): 101000036791600003-8 heart foil balloons (cream, chocolate, caramel, sage green, pink, blue). Every product type
(BALLOON, HOME, PARTY_SUPPLIES, PARTY_DECORATION_PACK) fails Amazon's preview with 8560 "Your product details aren't complete enough to find a matching ASIN"
on externally_assigned_product_identifier: the barcode exemption looks refused for balloons. Drafts: scratchpad r3-decor/drafts.py.

## Dropped, and why
- Christmas table runners (14 variants, no options): one own photo each, the others show the other designs; no size anywhere; seasonal.
- Balloon accessory clips (7): supplier name and 1688 address on every photo, black-background shots, pack count unknown.
- Grass and mushroom hair clips (8): shared photos mix variants and the term turned out to be a hair accessory, not decor.
- Foil balloon 101000036791600002 (ribbon roll): five rolls in the photo, pack count unknown, busy background.
- Screw sticker 101000001102600015 ("Photo frame stickers"): option does not say what differs.
- Every supplier lifestyle photo for the foil balloons shows other colours and a Marshall speaker; the wall sticker group/woman photos show other designs.

## Lessons
- `recolour._parts` crashed (cv2.kmeans on 0 pixels) when a photo's product mask was empty, which killed next_batch after it had recorded the variants as tried; guarded in harness/recolour.py.
- Crops of clear plastic (screw sticker) come out ragged in features_photo (trim-white loses clear plastic); use a real photo crop with prep_photo instead.
