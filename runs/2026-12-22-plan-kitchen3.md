# Round 3 kitchen3: kitchen gadgets (BlueSailor), 22 Dec 2026

Earlier plans already used: spice rack, oil dispenser bottle, measuring spoons, drawer organizer, cutlery holder, silicone
baking mat, silicone spatula, sink organizer, fridge organizer, peeler. Peelers, graters and cutters are in
`rules/excluded.json` as sharp, so they were not tried.

## search_check (new step): 37 terms in 3 rounds, page 1 of Nayaglobal per term
Kept for batch 1 (10+ results, titles mostly the right kind): silicone oil brush (50+), sink strainer (16), soy milk
filter (28), garlic press (50+), bottle brush (50+), potato masher (17), rolling pin (36), kneading mat (50+), food
sealing clip (16), dish drying mat (31), sink soap dispenser (50+), dish drying rack (14).
Kept for batch 2 (after batch 1 gave 5): silicone cake mold (17), vegetable washing basket (50+), paper towel holder (50+),
egg poacher (24), dishwashing gloves (50+), silicone ice mold (16).

Dropped or reworded after search_check:
- bag clip (ziplock bags, hair clips, key rings) -> reworded "food sealing clip"; oil brush (scouring cloths, pot brushes)
  -> "silicone oil brush"; kitchen strainer and colander (sink filters, juice screens) -> "sink strainer", "soy milk filter";
  soap dispenser kitchen -> "sink soap dispenser"; microwave cover (rice cooker dust covers).
- Under 10 results: jar opener 2, ice cube tray 4, egg separator 7, pizza cutter 6, pastry brush 1, tea strainer 0,
  cling film dispenser 0, dish scrubber 0, oil strainer 3, cling wrap cover 0.
- Excluded kinds (sharp): cheese grater, egg slicer.
- Results mostly something else: kitchen tongs and ladle (aprons, hooks, ladies' clothing), spoon rest (spoons, chopstick
  racks), lunch box (disposable boxes, bags), draining basket and pot lid rack (storage racks of every kind), kitchen funnel
  (sink filters, spiral cutters), silicone lid (cups, phone cases), dish brush (scouring cloths), spice jar (labels),
  sponge holder (phone holders), kitchen shelf rack (hooks), chopstick holder (ceramic ornaments), food storage container
  (glass), rice spoon (cup brushes).
Lesson: 3 of 6 batch-1 terms still returned some other kind (potato masher gave eye shadow, sink strainer gave bags), so
read the titles of the first 8 results, not the count.

## Keepa per term (monthly units / best rank / median price), 22 Dec 2026
silicone oil brush 6,050 / 244 / Rs 159; sink strainer 8,250 / 199 / Rs 149; soy milk filter 700 (skipped, under 1,000);
garlic press 1,800 / 174 / Rs 256; bottle brush 13,500 / 83 / Rs 187; potato masher 6,150 / 1,167 / Rs 166; rolling pin
3,250 / 1,906 / Rs 233; kneading mat 5,200 / 91 / Rs 206; food sealing clip 6,200 / 730 / Rs 199; dish drying mat 7,200 /
2,013 / Rs 298; sink soap dispenser 14,000 / 102 / Rs 248; dish drying rack 17,550 / 84 / Rs 584.
Batch 2: silicone cake mold 10,000 / 634 / Rs 259; vegetable washing basket 5,450 / 1,239 / Rs 299; paper towel holder
10,150 / 120 / Rs 257; egg poacher 46,300 / 28 / Rs 429; dishwashing gloves 28,700 / 6 / Rs 168; silicone ice mold 9,300 /
956 / Rs 183.

## Result: 100 variants returned (50 + 50), 12 live
Live (12): garlic press (black), silicone oil brush (yellow), silicone drying mat 30 x 25 cm (grey), extendable steel
sink drying basket, drying mat with silicone plate rack, red round silicone egg ring, 6 yellow rubber dishwashing gloves
(S/M/L, standard and thickened).
Flags on the tracker (check_bet): estimated weight on the garlic press, mat, basket and rack mat (API 50 g); estimated
dimensions on the oil brush, rack mat and gloves; the six gloves are near-duplicates of one product and their material
is in doubt (option says PVC, title says latex).

## Dropped, with reasons
- Photos shared across variants that differ in colour or size: only the variants with their own clean photo were kept
  (oil brush: 1 of 5 colours; egg rings: red round only; mats: 1 of 2).
- Sink soap dispenser (4): only photo is a 3D render, variants indistinguishable (no options).
- Rolling pins (5 variants): a bare steel tube with dimension lines touching it; not recognisable as a rolling pin.
- Kneading mats (4): 2 photos each, mint photos against "olive green" option, printed text on the mat.
- Bottle brush (5): no options, so sizes cannot be told apart; potato masher (5): the products were eye shadow.
- Food sealing bags (4): not a clip, no clean main. Sink strainer (5): bags and masks, 2-3 photos.
- Garlic chopper (4): its photos do not show the colours in the options. Dish mat with a brand logo (BANGGU, 4).
- Cake moulds (9): no options, recoloured photos. Paper towel holders (8): mixed shapes, no options, unknown size.
- Vegetable basket (6): only 3 usable images for the one clean variant. Ice moulds (8): dimension lines touch the tray.
- Silicone scrub gloves (2): only one photo of the sold colour.

## Lessons
- prep_photo applies inpaint boxes on the whole original, then crops. A box next to a thin shape leaves colour smears,
  so crop first by taking a separate cutout if neighbours are close.
- DISH_DRYING_MAT, DRYING_RACK, PASTRY_BASTING_BRUSH, GARLIC_PRESS, FOOD_PREPARATION_MOLD needed only the attributes
  `required_attributes` lists; PROTECTIVE_GLOVE also needed `net_content_count` [{value: 1, unit: pair}].
