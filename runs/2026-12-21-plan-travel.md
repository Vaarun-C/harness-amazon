# Batch: travel and fitness accessories (BlueSailor), 21 Dec 2026

Terms, one kind each: travel organizer pouch, toiletry bag, resistance band, yoga mat bag, shoe bag, passport holder.
Why: light, non-electric, unbranded, big on Amazon.in; bags and bands are plain products with many colours and sizes.
All six passed the Keepa check (min 4,000/month), so one `next_batch(terms, 50)` call.

Keepa, 21 Dec 2026 (monthly units, best rank, median price): travel organizer pouch 41,100, rank 9, Rs 379; toiletry bag
32,200, rank 39, Rs 299; resistance band 34,200, rank 10, Rs 258; yoga mat bag 4,000, rank 142, Rs 322; shoe bag 22,250,
rank 7, Rs 198; passport holder 5,000, rank 100, Rs 399.

Result: 50 variants returned, 6 products. Live: 22 bets (6 shoe bags, 8 resistance bands, 8 yoga mat bags). Queued: 0.
Failed: 0. Demand: every kind sells well above the relaxed 500/month bar, so ASP above competitors was not a reason to drop
(shoe bag Rs 351-363 vs median Rs 198; band Rs 387-441 vs Rs 258; yoga bag Rs 806-1,979 vs Rs 322).

## Live
- Shoe bag (Nayaglobal 1010000575917): non-woven drawstring bag with clear window, dark grey and black, sizes
  27x36, 32x44, 36x45 cm (6 variants, ids ...700002-4, ...700006-8). Images: own-colour photo cut out as main, real group
  photo of all colours, size image and close-up image drawn from the real photo.
- Resistance band (1010000449561): 5 single TPE loops (green, blue, yellow, red, black, 600x50 mm, 10-50 lb), 2 with the strength
  mark printed (green, blue; titled "Printed Level Mark" because Amazon rejected an identical title as a duplicate), and
  the 5-band set with bag and manual. Images: own-colour band cut out, real group photo, size (30 cm lay-flat, half the
  60 cm loop) and box images; the set uses the supplier's white photo of the five bands.
- Yoga mat bag (1010000463646): black polyester drawstring bag, flat and round bottom, 55x26 to 100x30 cm (8 variants).
  Each variant's own supplier photo has its size lines and Chinese label removed; close-up is real; size and box drawn.

## Dropped
- Cherry Bear shoe pouch (9 variants, 1010000078285): the bear print with "broun" is a Line Friends Brown look-alike
  (R43/R72); also 3 photos per variant.
- Toiletry bag (9 variants, 1010000576007): one photo per variant (3 for creamy-white, and two of them show another
  print), with Chinese and measuring lines; not enough real photos for 4 good images.
- Passport holder (8 variants, 1010000242293): "CHARM ETERNITY travel wallet" embossed on every cover (a brand name
  on the product); also photos show the brown variant for all colours.
- Shoe bag variants 1 and 5 ("support customization"): options don't name a colour or size.
- Yoga bag lifestyle photo with shoulder strap not used (strap differs from the top handle on most sizes); photos
  of three bags stacked not used (not one variant).

## Lessons
- Per-variant first photos often carry dimension lines and a Chinese tag on white; painting out every connected component
  that is not the biggest dark one (bag) leaves a clean main without inpaint smearing the product's rounded end.
- Single-colour band photos sit on a pink banner with Chinese: the cutout (mode cutout) removes the banner cleanly.
- Same product with a printed mark vs. plain gets rejected as a duplicate listing (error 100730) unless title and
  colour differ.
- required_attributes: SHOE_BAG needs item_length_width_depth, model_name, style, material, color; EXERCISE_BAND needs
  department, included_components, item_length_width, model_name, material, color; SPORT_EQUIPMENT_BAG_CASE needs
  item_length_width_height, model_name, sport_type, style, material, color. merchant_shipping_group was not needed.
