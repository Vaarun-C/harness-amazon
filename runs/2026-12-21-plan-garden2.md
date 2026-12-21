# Batch: garden and plants, second run (BlueSailor)

Terms: plant support stake, hanging planter, garden kneeler, plant labels, seed starter tray, plant saucer.
Why: light, non-electric garden kinds; the first garden run (plan-garden.md) used pot, gloves, watering can, stake, hanging planter, kneeler.

## Keepa (next_batch, min_monthly now 1,000)
plant support stake 2,250/month (rank 426, median Rs 268), hanging planter 2,000 (rank 55, Rs 299), seed starter tray 1,650
(rank 276, Rs 247), plant saucer 2,750 (rank 112, Rs 199). Skipped: garden kneeler 550, plant labels 200.
First call returned only 19 variants (4 products): the loose Nayaglobal search gave a monstera trellis, a moss pole, car
incense (for "hanging planter") and decorative PET tape (for "plant saucer").
Second call (replacements): plant watering spike 1,050, plant mister spray bottle 16,350 (rank 23), grow bag 4,500 (rank 34),
garden hose nozzle 4,250 (rank 74, Rs 225), plant trellis 1,700 (rank 592, Rs 469), seedling pot 1,350. 50 variants returned,
but search was off-target again ("grow bag" gave gel pens, "seedling pot" gave sorghum brushes and a live desert-rose plant).

## Result
- Live (1): 101000084031200001, black metal scroll plant trellis, set of 4 (84 x 27 cm, supplier's figures on its photo),
  CLIMBING_PLANT_SUPPORT_STRUCTURE, HSN 7326, ASP Rs 2,564. Flagged: price doubt (Rs 268 median competitors), weight doubt
  (0.1 kg for four 84 cm metal trellises), near-duplicate (product 1010000009640 is the same trellis; not listed).
  Main is one trellis cut from the supplier photo (check_main passes); the 4-trellis cut fails ragged_edge on thin wire, so it
  is image 2. Translated supplier banners ("Own factories", "Cross-border exclusively for use by...") cropped off images 3-4.
- Queued, NOT listed (AWS login expired: `aws login` needed for the S3 image upload): 101000002539600001, brass bib tap with
  hose quick connector (HOSE_PIPE_FITTING, HSN 8481, ASP Rs 1,531). Photos saved (4 images), demand saved, check_bet set
  (estimated dimensions 12 x 4 x 9 cm, weight and price doubt). Draft kept at
  /private/tmp/claude-501/s/227104299381/scratchpad/garden2/d/tap.json: call list_bet(variant_id, draft=that file) after login.
- Dropped: 2-pack trellis (photos show 4); duplicate trellis product 1010000009640; moss pole 102000000402200001 (clear
  tubes on white are ambiguous as a main, fails ragged_edge so list_bet would refuse, moss not included); car incense (Chinese
  on product, unrelated); PET tape 6 variants with no options (not a saucer); gel pens; sorghum brushes; desert-rose live plant;
  seedling trays 58392 (one photo set for 5 tray sizes, no photo specific to a variant); steel plant stakes 20 pcs
  102000000403800002 (main is a cropped bundle, API weight 0.1 kg for 20 steel poles is impossible); round/crescent/U trellis
  102000000401700001-3 (white wire on white, weight exactly 50 g, thin wire fails ragged_edge); mist nozzles 196868 (pack count
  unclear, 1688.com watermark); black brass tap 195300 (mixed single/double outlet photos, supplier watermark); taps 02-08
  (no options, same photos, only price differs).

## Lessons
- Term matching is loose: 4 of 12 terms returned unrelated goods. A term with a distinct noun ("trellis", "tap") worked.
- Thin white or black wire frames fail check_main's ragged_edge even when the image is clean; a single large item passes
  where a 2x2 group fails.
- A bundle API weight (0.1 kg) can be wrong for multi-piece metal sets: flag with check_bet.
- bets.json was overwritten between 21:05 and 21:20 by a nightly refresh: the live trellis bet (101000084031200001) is not in
  bets.json although list_bet sent it to Amazon. Don't call list_bet on it again.
