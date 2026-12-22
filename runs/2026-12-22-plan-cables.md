# Batch: cables, phone and desk accessories (BlueSailor), 22 Dec 2026

Category: non-electric phone and desk accessories. Earlier desk batch used desk organizer, pen holder, cable organizer,
laptop stand, book stand, monitor stand, so these are new kinds. Light, unbranded, big on Amazon.in.

search_check (page 1 of Nayaglobal, 30 terms tried in two rounds). Kept (titles mostly the right kind, 10 or more results):
- foldable mobile phone stand (50+; "phone stand" alone was mixed with chargers and clips)
- large gaming mouse pad (38; "mouse pad" alone was mixed with drawstring bags and car mats)
- keyboard wrist rest (40)
- cable organizer box (50+; data cable / charger storage boxes)
- cable winder (50+; silicone winders, self-adhesive cable holders)
- cable ties (50+; nylon and hook-and-loop)
- headphone stand (46; desk stands and hooks, no electronics)
- charger storage bag (50+; EVA digital accessory bags)
- webcam cover (45; plain sliding covers)
- laptop sleeve (50+; plain fabric sleeves)

Dropped or reworded after search_check:
- phone stand -> reworded "foldable mobile phone stand" (chargers, selfie clips in results)
- mouse pad -> reworded "large gaming mouse pad" (umbrella and drawstring bags in results)
- desk mat, desk pad: duplicates mouse pad / furniture feet and chair covers
- cable clips: same kind as cable winder, and the earlier desk batch dropped 10 clip variants
- laptop table, tablet stand: sand table models, safety corners, plain laptop stands (already done)
- phone ring holder: magnetic/wireless charging sheets mixed in
- phone pouch: waist bags, not a phone accessory
- earphone case: hard drive and digital accessories bags (covered by charger storage bag)
- phone holder for bike: only 5 results
- cable management sleeve: industrial conduits and pipes
- phone lanyard: DIY jewellery parts
- wrist rest: reworded "keyboard wrist rest" (orchids, aprons in results)
- monitor riser: 27 results but all laptop stands, already covered by the desk batch
- pop socket phone grip: 0 results; sticky notes holder: 2 results

## Result (one next_batch, 50 variants, 9 products; Keepa skipped keyboard wrist rest 700/mo and cable winder 300/mo)
Live: 10 bets (all preview-clean, 0 queued).
- 5 laptop sleeves (PORTABLE_ELECTRONIC_DEVICE_COVER): black 13", light grey 14-15", dark grey 15.6", pink 14-15", pink 15.6" (Rs 1,344-1,572).
- 2 cable management boxes for power strips, white and black, 23x11x12 cm (CORD_MANAGEMENT_COVER, Rs 2,537).
- 3 transparent divider cable storage boxes, small / medium / large (STORAGE_BOX, Rs 1,044 / 1,205 / 2,231).

Dropped, and why:
- Folding metal phone stand (7): the only photos are customisation promos (Chinese on the product, 2-3 left).
- Felt desk mouse pad (7): variant is brown; the only brown photo is a swatch, the rest show dark grey; supplier watermark photo.
- Webcam cover (8): photos are 3D renders (R21), weight 50 g in doubt.
- Nylon cable ties (6): photos show 4 sizes or carry supplier name and CE/SGS claims; no whole single-size photo.
- Self-adhesive cable clip (1): one real photo, pack count unknown, weight doubt.
- Quilt storage bag (8): outside the category, supplier promo on photos, options unclear.
- Laptop sleeve without handle 13" and 14-15" (2) and pink 13" (1): API weight 50 g / 755 g (vs about 210-250 g for the same sleeve) would misprice them.

Lessons:
- next_batch hit Nayaglobal 429s twice while other batches ran; the retry worked.
- Dimension-line drawings on transparent products can't be cleaned (cutout eats the plastic, inpaint hits the lines near the edge): use a clean shot of the same box as main and the drawing as image 2.
- 'pad' whitens near-white wall areas of lifestyle photos into a ragged patch: use the raw photo for lifestyle slots.
