# Home storage batch (BlueSailor), 21 Dec 2026

Terms (one kind each): under bed storage bag, storage basket, over door organizer, hanging shoe organizer,
magazine holder, vacuum storage bag. Why: all light, non-electric kinds that sell big on Amazon.in.

Keepa (21 Dec 2026, from next_batch): vacuum storage bag 23,000/month (best rank 22, median Rs 599, 20 sellers);
storage basket 21,600 (rank 212, Rs 248); under bed storage bag 9,500 (rank 90, Rs 399); over door organizer 1,900;
magazine holder 1,750; hanging shoe organizer 1,300. None skipped (min 1,000). One next_batch call, 50 variants back
(about 10 products, mostly variants of the same few products; Nayaglobal search is loose).

## State: BLOCKED ON AWS LOGIN
`list_bet` uploads images to S3 and fails with `LoginRefreshRequired: Your session has expired ... aws login`.
Photos, verdicts and demand notes are saved (bets queued, with checks flagged); only the `list_bet` calls remain.
Drafts: scratchpad/storage/list_vac.py (13 vacuum bags: `list_vac.py list 04 05 ...`) and list_other.py
(`list_other.py 101000040966100001 101000022898000001`). STORAGE_BOX also asks for merchant_shipping_group
(value not known to me; not tested without credentials).

## Queued (photos + demand saved, not yet on Amazon)
- 13 valve vacuum compression bags (PET), sizes 30x40, 35x50, 40x50, 40x60, 50x60, 50x70, 60x80, 70x100, 80x100,
  80x110, 80x120, 100x120, 100x130 cm (variants 1010000456832 00004-00009, 11, 12, 14, 16-19). Images: supplier main
  (stack of bags on white), how-to steps (Chinese already English), size image from the flat-bag photo with the size
  from the option, what's in the box. Hand pump not included (title says so). Flagged: near-duplicates, estimated
  1 cm height, identical weight across three sizes.
- Quilt / under bed storage bag, 101000040966100001 (Rs 1,040, 221 g): 9 variants with no options and the same photos
  (differ only by weight/price): one bet. Dimensions 55 x 40 x 20 cm are an estimate, flagged "estimated dimensions".
- White slim storage box 23 x 8.5 x 7 cm, 101000022898000001 (Rs 984): dimensions are printed on a supplier photo.
  Only 3 real photos plus a drawn size image.

## Dropped, and why
- Hand-roll PA vacuum bags (4 variants): only one photo shows a hand-roll bag, the others show valve bags.
- Hand pump (variant 13) and electric pump (variant 15, battery): accessory / battery.
- 10-piece vacuum set (101000058038100002, 5-piece 101000058038100001): weight 80 g for both 5 and 10 bags plus pump
  can't be right, sizes ("medium/large") unknown, claims on photos.
- Fridge basket (8 variants): no options, can't tell which colour each variant is; factory photos; Rs 1,907 vs about
  Rs 150 for the kind.
- Over-door slipper rack (8): bear-head design (BE@RBRICK look-alike) and Chinese on most photos.
- Under-cabinet extendable rack (3): one usable photo, colour and 30-50 vs 50-90 cm range unclear, Rs 2,875.

## Lessons
- Photos with Chinese rewritten by OCR can still carry supplier promo ("Spot delivery") and unbacked claims
  ("saves 75%", "mothproof"); inpainting over lifestyle photos smudges the product, so drop them instead.
- Size variants often share one photo set: build main plus how-to plus size plus box images in a script.
- Parallel batches: AWS credentials expired mid-run; check `aws sts get-caller-identity` before listing.
