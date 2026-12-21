# Selection run, 21 Dec 2026: kitchen tools and storage (BlueSailor)

Terms (one kind each): spice rack, oil dispenser bottle, measuring spoons, kitchen drawer organizer, cutlery holder,
silicone baking mat. Skipped as done earlier: silicone spatula, sink organizer, fridge organizer, peeler.
Why: small, light, non-electric kitchen kinds that sell big on Amazon.in, where our distinct variants can sit above the
cheapest price.

Keepa per term (monthly units, best rank, median price): spice rack 10,100 / 959 / Rs 309; oil dispenser bottle 27,200 /
82 / Rs 269; measuring spoons 6,600 / 174 / Rs 269; kitchen drawer organizer 6,500 / 1,207 / Rs 569; cutlery holder
4,750 / 2,609 / Rs 294; silicone baking mat 5,500 / 91 / Rs 288. None skipped. Extra Keepa checks for products that
were a different kind from the term: glass oil dispenser bottle 26,300; fridge storage bin transparent 5,800; measuring
scoop powder 4,900; silicone air fryer liner 12,500; bathroom corner shelf 21,150.

Result: next_batch returned 50 variants in 7 products (the slow part: about 30 minutes, the machine was busy with
other batches). Demand bar relaxed mid-run (500+/month passes even when our ASP is above competitors); nothing was
dropped on demand or on missing dimensions, so no re-check was needed.

## Live (2)
- 101000044655700001 transparent 40 ml measuring spoon (Rs 334).
- 101000044656100001 transparent 20 ml measuring spoon (Rs 321).
Both mains cut out from the real black-background photo; check_main clean; passed Amazon's preview first time.

## Queued, blocked by check_main "ragged_edge" (8)
Photos, demand notes saved; list_bet refuses only because `images.qa_main` flags "ragged_edge" on clear glass and clear
plastic: its thin 1 px edges don't survive a 3x3 opening at 400 px. The mains were looked at and are clean.
- 6 glass oil dispenser bottles (square, 200 ml and 280 ml, nozzle black / gold / silver): 101000052362800001-06
  (Rs 2,092-2,136). Mains are each variant's own size photo, cropped to the bottle (lines and badge outside the crop).
- 2 transparent storage bins, small 20.5 x 13.5 x 8 cm (101000001493300003, Rs 1,723) and medium 24.5 x 17.2 x 10.5 cm
  (101000001493300006, Rs 2,852). Mains are the supplier's white tray photo; image 2 is the variant's own size photo.
Drafts for all eight (titles, bullets, descriptions, required attributes for BOTTLE / STORAGE_BOX) are written and
pass the length checks; to publish after the check is relaxed or waived for clear products, run
`uv run python <scratchpad>/kitchen/list.py all` (script was in the agent scratch dir).

## Dropped, and why
- Bathroom triangular shelf (9 variants; matched "spice rack"): not a kitchen product, 2-3 photos each, Chinese on the
  product, bottle brands visible (PANTENE, THE RAIN) and red banners; ASP Rs 2,100-2,800.
- Resin glue/stirring cups (5 variants, no options): the photos are a mixed kit, no clean main of one item, 3 photos.
- Silicone pen holder (8 variants; matched "cutlery holder"): every photo has pens or brushes in it, so no bare main
  without a prop; recolour not needed but nothing to build a main from.
- Silicone air fryer liner (8 variants; matched "silicone baking mat"): the red variants only have muddy recoloured
  photos (R84: dropped); the gray ones' only white photos have dimension lines touching the product, and inpainting
  destroyed the product, so no clean main. Variant shapes (round vs square, 16 vs 19 cm) also don't match the photos.
- Oil bottles in 350 ml and 500 ml (3 variants): no size photo of their own and the only white main has a Chinese
  watermark remnant on the glass base.
- Other storage-bin variants (6): 5 have a different shape from the only clean main (narrow box, divided box, lidded
  box); the divided box has no white photo without dimension lines.
- Photos dropped inside the listed products: oil lifestyle photo with a MOLIMOLI label brand, hand photo with a Chinese
  watermark, 4-bin group of other shapes, white 20 ml spoon variant dropped (cutout against white fails ragged_edge and
  vanishes into the white background).

## Lessons
- next_batch took about 30 minutes with several batches running; Keepa was not the slow step (CPU contention).
- Clear glass and clear plastic mains fail `qa_main` ragged_edge even when visually clean: needs a decision.
- Supplier size photos carry the dimension lines close to the product; a crop that excludes the lines and the badge
  works for photos taken straight on (oil bottles) but inpainting fails when lines touch the product (air fryer liner).
- Variant photos are shared across a product's variants (oil bottles): the dimensions photo per colour/size is the only
  reliable per-variant photo; use it for the main by cropping.
