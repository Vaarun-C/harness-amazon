# Selection batch, 22 Dec 2026 (evening): focus kinds from rules/selection.json

Source Nayaglobal, destination amazon_in_eshwar. First batch steered by `selection_plan` (Search Query Performance
analysis, Aug-Nov 2026).

## Why these kinds
- Pet winter clothing (BLUETAILS): dog sweater searches 6,805 (Oct) -> 29,746 (Nov); our cart rate 17% vs 13.7%;
  buyers paid Rs 374-559; 25-42% of orders within 2 days, so our slow delivery is tolerated. Season runs to February.
- Cat nests and houses (BLUETAILS): cat house 51,565 searches, 558 orders at Rs 725, 38% within 2 days.
- Car seat gap fillers (BLUEGEARS): 11,040 searches, 329 orders, 3% purchase rate, 12% within 2 days; paid Rs 229.

## Terms (search_check)
- Kept: "pet sweater" (45, nearly all pet), "cat winter clothes" (50+, pet clothes), "dog winter jacket" (36),
  "cat nest" (50+, nests, mats and scratch-board nests), "car seat gap filler" (13, all the right kind).
- Dropped: "dog sweater" and "dog sweater small" (mostly doll clothes), "cat house" and "cat bed" (mixed household
  items), "pet hoodie" (raincoats and adult hoodies), "cat scratch mat" (sofa covers and rugs).

## Batch 1 result (50 variants)
Keepa: pet sweater 2,650/month (median Rs 299), cat winter clothes 3,850 (Rs 399), dog winter jacket 2,400 (Rs 374),
cat nest 3,300 (Rs 985), car seat gap filler 1,300 (Rs 245). No term skipped by selection.json.
42 survivors, 7 products. Dropped:
- DaDaGou pet clothes (1010000021609): brand on the photos.
- "Cat nest" 1010000456650: a cardboard packing box.
- Car seat gap filler 1010000000231: "Youlian Car Products" (supplier brand) on the photos.
- Pet sweater 1010000021306: no colour options, variants indistinguishable.
Left: bee hoodie 1010000021575 (5 sizes, 5 good photos, Rs 1,021) and padded dog vest 1010000567685 (10 colours,
XS only, one real photo per colour, Rs 961).
**Price**: every survivor is 2.3-3.4x what shoppers paid on its term (`dearer`): bee hoodie Rs 1,021 vs Rs 299-420
paid; the gap filler was Rs 747 vs Rs 229. Paused for Varun's call before listing.

## Varun's call: option 1 (list anyway, flag the price doubt)
- Bee hoodie 1010000021575, bets 288-292 (XS-XL), Rs 1,017, BLUETAILS, PET_APPAREL, HSN 42010000. Images: padded
  main, in-use, 2-step "how to put it on", size chart drawn from the supplier's table (chest, back length, pet weight;
  jin converted to kg). Weights from the description (50-107 g). Family 1010000021575-P1017, theme SIZE, all accepted.
  Flagged: price doubt; fabric (Polyester) is an estimate.
- Padded dog vest 1010000567685 dropped: XS only and one real photo per colour; the rest are group shots of all colours.
- PET_APPAREL took color, size, fabric_type, breed_recommendation, model_name, specific_uses_for_product, style and
  item_dimensions ({length, width, height} in centimeters) without errors.
- "pet sweater" did not match the focus terms (focus matches by substring of the term); add "sweater" to the focus if
  wanted.

## Batch 2: dog hoodie, dog coat, pet winter vest, cat scratching board (50 variants)
Keepa: dog hoodie 2,100/month (Rs 384), dog coat 3,500 (Rs 331), pet winter vest 1,350 (Rs 319), cat scratching board
3,950 (Rs 300). Listed: frog hoodie 1010000021470, bets 293-303 (green XS-XXL, pink S-XXL), Rs 1,360; size chart drawn
from the supplier's table; weights estimated 80-200 g (supplier's 50 g placeholder). Dropped: MAIZAI vest (brand on
photos), quilted vest ("sunnyday come" label on the product, shop watermark), Pipi dog coat (2XL only, Rs 2,922),
optionless velvet vest, jute scratching boards (61x40x9 cm: 4.4 kg by volume), SUNEAST cat corner brush (logo),
black fleece coat (S/M only, no size table).
Code learned: brand on photos and sizes on photos over 2 kg by volume now drop automatically; size_chart_photo tool.

## Batch 3: dog sweatshirt, pet cotton coat, cat sweater (dog pajamas skipped, 250/month)
Keepa: dog sweatshirt 1,000/month (Rs 398), pet cotton coat 4,350 (Rs 379), cat sweater 4,000 (Rs 299).
Listed: sherpa tribal-stripe pullover 1010000021307 (bets 304-309, XS-2XL, Rs 728-1,281, size chart from the
description table) and knitted Christmas sweaters 1010000021306 (bets 310-323, 7 designs x No. 6 / No. 10, Rs 1,809 /
1,866 on Nayaglobal's 0.5 kg; on the table's 40-64 g they would be Rs 685 / 771: asked Varun). Pink strawberry design
dropped (white collar blends into the background). Frog hoodie family made (COLOR/SIZE, all accepted).
Auto-dropped: 7 variants with brand on the photos.
Code learned: description_photos tool (size tables live in the description images).
Also from batch 3: padded harness coat 1010000567611 (4 colours x S/M/L/XL, Rs 2,488-2,864, about 7x market:
flagged), each colour with its own white photo and on-dog photo from the description. Dropped: red lucky-dog
sweatshirt (one photo of its print). Knitted sweater families made (No. 6 and No. 10, COLOR).

## Batch 4: dog sweater, cat bed, pet blanket (dog scarf skipped, 150/month)
Keepa: dog sweater 2,450/month (Rs 372), cat bed 4,200 (Rs 399, 14% within 2 days), pet blanket 2,700 (Rs 419).
Listed: rabbit-print blanket mat 1010000840853 (S/M/L/XL, Rs 1,561-1,867). Dropped: 10 cm doll clothes with a REDnote
watermark, cat repellent spray (no photos, brand), HEYU flannel blankets, blanket styles without photos of their own.
Code learned: social-app watermarks count as brand; shared_photos flag.

## Batches 5-9 (reruns of pet clothing terms, cat house, cat nest)
Listed: harness coat 2XL (4), knitted sweaters No. 4/8/12/14/16 (35 more sizes), navy teddy duffle coat 1010000567632
(XS-XL). Dropped: round cat nests and padded vests (one photo per print), cow onesie (character group shots), "drew"
smiley sweatshirt and "Pomii" hoodie (brand copies), khaki teddy coat (no clean cutout), fleece coat (no size table),
coat duplicates relabelled with other pet weights. Run total: 100 new bets (288-387).
