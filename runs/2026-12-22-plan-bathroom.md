# Batch: bathroom accessories (BlueSailor), 22 Dec 2026

Earlier plans used no bathroom term (the only bathroom items seen were stray hits: a triangular corner shelf, sink drains).
Non-electric, light, rarely branded, many shapes and colours; no batteries, mains, glass or worn jewellery.

## search_check (page 1 of Nayaglobal per term; results count, titles mostly the right kind)
Kept (all 50+ results, titles on kind):
- toothbrush holder, soap box draining, adhesive wall hook, suction cup hook, toilet paper holder,
  bathroom slipper rack, bath mat anti slip, shower head holder, towel rack, bathroom organizer.

Dropped after search_check:
- shower caddy: 2 results, both off-kind (jujube candy gift box, a shower head).
- hair catcher drain: 6 results (under 10). hair drain stopper silicone: 0.
- shower gel bottle hanger: 8 results (under 10).
- shower curtain hooks: 12 results but mostly curtains, ceiling hooks and rods.
- sink drain strainer: 14 results, almost all kitchen sink strainers.
- soap dispenser: results are sink pump extension tubes and pump heads, so reworded to "soap box draining" (the soap dish kind).
- soap dish: mix of soap dispenser extension tubes and soap boxes, replaced by "soap box draining".
- toothbrush cup: same products as "toothbrush holder".
- bathroom wall hook towel: same products as the two hook terms.
- bath pillow, shower cap: mostly disposable hotel bedding and caps (not the kind).
- laundry basket: not a bathroom kind, mix of sink strainers and storage baskets.

## Result (next_batch of 10 terms, 50 variants, 12 products)
Keepa (monthly units / best rank / median price): toothbrush holder 13,900 / 342 / Rs 179; soap box draining 2,850 / 350 / Rs 188;
adhesive wall hook 35,600 / 4 / Rs 149; toilet paper holder 9,600 / 120 / Rs 284; bath mat anti slip 12,300 / 205 / Rs 369;
shower head holder 1,300 / 799 / Rs 299; towel rack 6,900 / 171 / Rs 998; bathroom organizer 43,200 / 13 / Rs 359.
Skipped by Keepa (under 1,000): suction cup hook 900, bathroom slipper rack 250.

Live: 8 (BlueSailor). 3 soap dishes (grey blue, khaki, light green, SOAP_DISH, ASP 406), 1 black toilet paper holder with
shelf (TOILET_PAPER_HOLDER, ASP 1,097), 1 mars green anti-slip bath mat 72 x 36 cm (RUG, ASP 2,453), 3 black suction cup
telescopic towel rods 30-60 / 50-100 / 65-130 cm (TOWEL_HOLDER, ASP 1,329 / 1,476 / 1,615).

## Dropped, and why
- Adhesive hook / toothbrush hook set (7 variants, 536681): each variant is a different hook; shared photos are spec sheets of the other hooks; Chinese on the product.
- Screw-in adhesive hooks (6, 011026): 2 photos each, Chinese on the product in the rest, supplier name on photos.
- Soap box 465093 (3): soap bar with brand text (ACCA KAFFA) in photos. Creamy-white soap dish: cutout lost the white left edge.
- Stainless towel/paper-towel bars 136206 (3): marketplace logos, "Liren" brand, smudged own photo.
- Tissue holder 13623: white variant has only black shared photos; variant 3 near identical to 1 with no option text.
- Bath mat: 5 other colours have one lifestyle photo each, the white-background photos are green only.
- Towel rod milky white (3): own photo smeared where Chinese was erased, shared photos are black.
- Shower head holder (6, 464609): mixed designs under one title, supplier factory name and 盗图必究 on photos, can't tell variants apart.
- Wall storage box 280399, corrugated suction shelf 466507, corner shelf 465059: brands on props (Olay, meraki, LUNA, Nordic, TIARE), factory watermark, or a different product in the white photos.

## Lessons
- Inpainting dimension lines that run along the product edge damages the rim; rembg cutout removes most of the lines, then inpaint only the remaining line segment away from the product.
- white products on white cut out badly (left edge lost): use pad mode only if the photo is already white and has no lines.
- Lifestyle photos in bathroom products nearly always show branded bottles (Olay, Chanel-like), so check every prop.
- RUG needs unit_count in square metres; TOILET_PAPER_HOLDER and SOAP_DISH take fabric_type, installation_type/item_shape, item_length_width.
