# Bike and car accessories batch (BLUEGEARS), 21 Dec 2026

Terms planned: bike bottle cage, bike bell, car headrest hook, bike mudguard, car cup holder, bike saddle cover.
Why: non-electric, light, steady sellers on Amazon.in.

Keepa (next_batch, 21 Dec 2026), monthly units / best rank / median price:
- car headrest hook 7,200 / 106 / Rs 258
- bike bell 6,700 / 94 / Rs 160
- bike saddle cover 3,450 / 206 / Rs 344
- bike bottle cage 1,700 / 561 / Rs 288 (passed, but no variant survived the filters)
- bike mudguard 700 and car cup holder 450: skipped (under 1,000).
Replacement call (the only second call): car mobile holder 13,000 / 36 / Rs 299, bike phone holder 11,600 / 126 / Rs 265,
car seat back hook 6,750 / 106 / Rs 258, car trash bin 5,850 / 110 / Rs 279, bike handlebar grips 2,200 / 468 / Rs 229,
bike basket 300: skipped.

Result: 100 variants returned over two calls (50 + 50). 3 passed everything and are saved as queued bets with photos,
demand notes and a draft that passes Amazon's preview. **None is live: the AWS login expired (`aws login` needed), and
list_bet uploads the images to S3 first.** Drafts: scratchpad/bikecar/{hook_draft,bin_draft,bin2_draft}.json.

Queued, not yet live:
- 102000000271100002 BLUEGEARS Car Headrest Hooks, set of 2, black (Rs 648). 4 images: padded main, two black+beige
  group shots, drawn box image. 115 x 15 mm and 20 g each come from the description; height 4 cm is estimated (check_bet).
- 101000056509100002 BLUEGEARS Car Trash Can, black PP push lid (Rs 1,580). 15.5 x 7 x 13.5 cm from the supplier photo
  and description; capacity 1 litre estimated (check_bet).
- 101000056509100003 BLUEGEARS Car Dustbin, ABS (Rs 1,600). Same product and photos as the PP one, different material
  and title (check_bet: near-duplicate).

Dropped, and why:
- Hamburger / burger / food / flower / bow bike bells (23 variants): every photo is the bell on a cluttered handlebar or
  scooter (rembg would keep the handlebar, no isolated shot for a main); flower variants show a Shimano shifter; the
  dog bell is a Gromit-like character, popcorn has Chinese on the product, snowman has a Chinese label; each food variant
  has one own photo plus shared photos of other variants.
- Black plain bell: one own photo.
- Headrest hook 1PC (102000000271100001): every photo shows two hooks, so a one-hook listing would mislead.
- Saddle covers (31): brands on photos (XUNTING, ESLNF, PIKEXI, JANQI, Youli, shinetour) or Chinese printed on the cover;
  the unbranded one (28 x 18 cm) has 2 photos.
- Car phone holders 13484 (pack count unclear, Disney-like castle on the phone screen, LETSGO and skincare brands on
  other photos, no size), 13272900 (accessory ball-head mount, renders, "Source factories" promo), bike phone holder
  58890900 (photos mix an elastic holder with a clamp, one CGI render).
- Trash bin 58085300 (Zhongheng, brand Ming che zhi bao), bin + bag-roll bundle 56509100006 (no photo of both), grey/pink
  bins (3 photos or fewer).
- Handlebar grips (11): supplier brands (HTX, Tongxi, Bai Yanchen), 3 photos or fewer.
- Seat back hook 84009900 (black, white): two own photos each; the rest show other colours.
- Seat back hook 83953400 (Ledao L90 car-specific, 1-2 photos).

Lessons:
- Bike bells and bike accessories are shot on bikes: nothing to cut out for a main. Prefer kinds photographed on white.
- A "Pack" variant whose photos all show two items cannot be listed as one item.
- AWS login expiry stops list_bet only after photos and demand are done; preview the draft with the real attribute set
  (scratchpad/bikecar/preview.py, dummy image URL) to find attribute errors without S3.
- TEMPORARY_HANGER_HOOK wants item_dimensions (not item_length_width_height); TRASH_CAN took item_length_width_height,
  room_type, item_shape, capacity, opening_mechanism; merchant_shipping_group "legacy_template" is refused: leave it out.
