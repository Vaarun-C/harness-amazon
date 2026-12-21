# Batch: beauty and hair tools (BlueSailor), 21 Dec 2026

Terms, one kind each: makeup brush set, makeup organizer, hair claw clip, makeup sponge, wide tooth comb,
jewellery organizer box. Why: non-electric, light, unbranded, big on Amazon.in; worn jewellery stays out (R103), jewellery
boxes are fine. All six passed the Keepa check (min 4,000/month), so one `next_batch(terms, 50)` call.

Keepa, 21 Dec 2026 (monthly units, best rank, median price): makeup brush set 15,550, rank 1,236, Rs 533; makeup
organizer 30,900, rank 52, Rs 316; hair claw clip 6,450, rank 767, Rs 195; makeup sponge 8,700, rank 1,243, Rs 155;
wide tooth comb 10,250, rank 958, Rs 155; jewellery organizer box 16,000, rank 458, Rs 299.

Result: 42 variants returned, 6 products. The jewellery organizer box term gave no survivors. Live: 0. Queued: 0. Failed: 0. Every product failed at the
rules or photos step, before demand.

## Dropped, and why
- Single makeup brushes (Lanruoxinghe, 9 variants, Rs 535-1,367): 6 are animal hair (squirrel, wool, horse), left out.
  The 3 fibre ones (concealer, lip, angled eyebrow) have one own photo each (brush plus two close-up insets); the
  other four photos are 22-50-brush sets the buyer doesn't get. No size anywhere for these brushes (the description's
  size chart is for another handle colour in a navy "Milky Way" set), so no size photo. Main + close-ups only: under 4 good images.
- Acrylic desktop drawer box (Aiyouhui, 9 variants): supplier brand Aiyouhui, perfume brands (BYREDO, MUUTO, BOUQUETAROMA)
  and Chinese printed on the product in the photos; two of the photos show another colour only.
- Pumpkin claw clips (5 variants): 1 photo left per variant, Chinese on the product in the other five.
- Mini 1 cm claw clips (keepin, 3 variants): supplier brand keepin; "randomly mixed colours" with no pack count anywhere
  (R90); shape photos show all shapes at once; not claw clips in the sense of the term.
- Glasses nose pads (8 variants, matched "makeup sponge" by accident): not the term's kind; Keepa for "glasses nose
  pads" 1,050/month, best rank 1,723, prices Rs 149-579 against our ASP 621; pack count unknown and shape/size not
  tied to any photo.
- Sandalwood massage combs (8 variants, no options): each variant has one own photo (black background, Chinese name
  of the shape in the data only); the other four photos show a different comb (the 5-ball hand comb). No dimensions for
  the large-handle comb (only the 5-ball comb says about 10 x 6 cm); it's a scalp-massage comb, not a wide-tooth
  detangling comb. Under 4 good images.

## Lessons
- Searching "makeup sponge" and "wide tooth comb" returned unrelated products (nose pads, massage combs): Nayaglobal
  search is by title words, so Keepa demand for the term says nothing about the product returned. Check `title` before
  spending photo effort.
- Many Nayaglobal variants of one product share their group photos and have only one own photo. For those, 4 good
  images needs a size from the description plus the real photo's close-ups; if the description has no size, drop early.
- Next time try terms Nayaglobal titles are likely to use: hair brush, hair scrunchie, makeup pouch, toothbrush holder,
  nail clipper, eyebrow razor (check sharpness), hair band.

## Second look under Varun's relaxed rules (21 Dec 2026)
Rules now: a kind selling about 500+/month passes even when our ASP is higher; missing dimensions never drops (estimate from photos, flag with check_bet).

### Glasses nose pads: 8 variants listed (BlueSailor, product type HOME)
- Demand: Keepa "glasses nose pads" 1,050/month, 20 sellers, best rank 1,723, Rs 149-579 vs our Rs 621. Passes. Competitors sell 10-48 pairs; ours is 4.
- Pack count found: the supplier text says the price is per sheet and one sheet = 4 pairs; photos show 8 pads per sheet. Sold as 1 sheet of 8 pads (4 pairs).
- Variants: shape (water drop / oval / half-moon) x colour (flesh / black) x 1.0 or 1.5 mm. The six supplier photos are shared and mix shapes and colours, so each variant's main is its own sheet isolated from a real photo (other sheets painted white along a line between cards; the water-drop flesh and half-moon cards were cut with a polygon). Image 2 is the real group photo (Chinese caption painted out of photo 1), 3 is close-ups cropped from real photos (the in-use crop only where pads match the variant colour: flesh uses the glasses shot, black uses the metal-frame shot), 4 is what's in the box.
- Estimated: sheet size 6.5 x 4 x 0.2 cm (scaled from the glasses in photo 1); no size image. Flagged with check_bet, with weight 50 g, thickness unseen in photos, pack count.
- Weak spots: half-moon main has a corner hidden under another card in the source (straight cut on the backing card); half-moon close-ups clip neighbouring pads; white card on white main has a faint edge only (R42 outline not added). Variant 101000047571300001 wording says pads "suit frames of different sizes" (unbacked); flagged.
- Product type HOME because CORRECTIVE_EYEGLASSES needs lens/arm/bridge; HOME needed colour, size, item_dimensions.

### Sandalwood massage combs: 8 variants NOT listed
- Demand would pass ("scalp massage comb" 26,550/month, 20 sellers, best rank 281, Rs 59-1,699; wooden ones about 1,000/month, Rs 217).
- Each variant has exactly one real photo (own shape on black, green Chinese caption). Photos 3-6 are another product (5-ball comb) and the catalogue banner (many combs, Chinese title, renders) are not usable. Chinese caption painted out cleanly and the comb cut onto white: eight good mains (check_main passes). Close-up crops (interior wood-grain windows) and the box image were built, but a second features image was blurry and cut across the product, and everything comes from one photo. That gives 3 reasonable images (main, close-ups, box) against the 4-image minimum, so none were saved. Files: scratchpad beauty2/comb<N>_main.jpg, comb<N>_featA.jpg and work/<variant>/box.jpg. If Varun accepts 3 images, saving and listing takes a few calls.
- Variants by own photo: 1 half-moon wide-tooth, 2 wave, 3 triangle, 4 chubby hand (5 legs), 5 dolphin, 6 large handle (wide tooth, 90 g, ASP 782), 7 small monster, 8 frog (ASP 538). 2, 4, 5, 7, 8 are scalp massagers, not combs.
