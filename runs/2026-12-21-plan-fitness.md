# Fitness and sports accessories batch (BlueSailor), 21 Dec 2026

Terms, one kind each: skipping rope, yoga block, gym gloves, sweat wristband, foam roller, hand grip strengthener
(resistance bands and yoga mat bags were done earlier). Why: light, non-electric, big-selling kinds on Amazon.in.

Keepa (next_batch, 21 Dec 2026), monthly units / best rank / median price:
- hand grip strengthener 19,850 / 6 / Rs 179
- gym gloves 8,550 / 22 / Rs 299
- skipping rope 6,200 / 31 / Rs 158
- foam roller 6,050 / 69 / Rs 549
- yoga block 3,450 / 247 / Rs 498
- sweat wristband 1,350 / 337 / Rs 149
All passed (min_monthly is 1,000). Our ASPs (Rs 567-1,913) sit above competitors everywhere; demand passes on the
relaxed bar (a kind selling 500+/month).

Result, call 1: 50 variants returned, 9 products. Nayaglobal search is very loose here: no real skipping rope, yoga
block or foam roller came back (a bicycle-handle foam grip, hemp rope, yoga clothing, Christmas foam berries).

Call 2 (replacements: ab roller wheel 2,600; push up bar 31,350; jump rope 6,500; yoga stretching strap 4,600;
knee support brace 17,000; badminton grip tape 4,000): 40 variants, 4 products, none usable: a bathroom sink drain
(matched "push up"), decorative polyester cord (matched "jump rope"), a yoga suit (clothing, Rs 2,500), and a knee
patella strap with the CAiLORMi brand on the photos and 3 photos per variant.

Ready (photo verdict and demand saved, flagged with check_bet), NOT yet on Amazon:
- 101000023024900006 sweat wristband, light purple, 8 x 8 cm (Rs 611)
- 101000023024900007 sweat wristband, light green, 8 x 8 cm (Rs 611)
- 101000023024900001 sweat wristband, grey (Rs 567; 8 x 8 cm assumed, flagged)
- 101000001250000001 wrist strengthener with 1 pair of gloves (Rs 1,010)
- 101000001250000004 set: 2 wrist strengtheners + adjustable hand grip + gloves (Rs 1,913)
Drafts: scratchpad fitness/drafts.py; run fitness/lb_all.py (calls list_bet for the five). list_bet failed before any
call to Amazon: images.upload to S3 raised LoginRefreshRequired (the AWS CLI login has expired: `aws login`).

Flags for Varun (check_bet): estimated wrist-strengthener size 22 x 13 cm and weight 300 g / 700 g (API says 0.001 kg,
and the ASP was priced on it, so it may be too low); wristband pack count (listed as 1; API 18-49 g), item height set
to 8 cm; grey wristband size assumed 8 x 8 cm; ASPs far above competitors.

Dropped, and why:
- Skipping rope 1023 (1 variant): a bicycle handlebar foam grip, not a rope; supplier brands HUA SHENG / lwasheng on photos.
- Hemp rope 3424 (8): craft rope, not a skipping rope; Chinese and supplier promo on photos; ASP up to Rs 2,894.
- Yoga clothes 5583 (9): clothing, Rs 2,248, no usable photos (Chinese and supplier name on every photo).
- Silicone finger grips 1142 (2): supplier company name on every photo, 1 photo left.
- Boxing gloves 1276 (6): Venum-style print with pixelated logos (famous design, brand), supplier name Ruiya on photos.
- Wristbands 2, 3, 4, 5, 8 (no options): only 3 photos each and no colour named.
- Christmas foam berries 3051 (8): decoration, not fitness.
- Hand grip set variants 2, 3, 5, 6, 7, 8: photos don't show what the variant is (poster only), or the main has Chinese
  (variant 3), or a counter-display grip whose power source is unknown (variant 5).
- Wristband photos 2 and 3 (logo prints incl. AIA, BeAMonkey; RIZI brand): dropped from every wristband bet.

Lessons:
- These terms sit on Nayaglobal categories with few real matches: the term check passes on Keepa but search returns
  look-alikes. Pick terms Nayaglobal actually stocks (or search first, then Keepa).
- Photos with a promo banner, a "+" sign and a gloves inset: crop the banner and inpaint the rest, then pad.
- Translated poster photos sometimes keep a smudge where text was removed ("ow to use t", "your swing"): crop a clean
  half of the poster instead of inpainting.
- API weight 0.001 kg means missing; the ASP is then wrong too.
