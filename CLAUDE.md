Hand mechanical work to a Haiku subagent, and only go deep yourself on hard tasks

# Amazon bets harness

Goal: 100 orders/day on Amazon.in (account eshwar) by February 2027. A bet is one Nayaglobal variant listed
(`new`) or one existing listing reworked (`enhance`). Bets are experiments: never kill one. Losers are flagged in
the tracker; for winners, add up to 3 similar variants as new bets. Read `rules` (the tool) before any photo or
listing work. Code style: KISS, DRY, no docstrings, short comments only where non-obvious.

## Before any harness work (Varun's rule)
1. `run_options`, then ask Varun which source to take products from, listing the `sources` it returns (what the harness
   can already use). Wherever he names, sourcing starts there; filtering and everything after follow from it.
2. Check `modal`: this month's Modal spend must be under $30. If it isn't, stop and tell him.
3. Ask where the listings should end up, listing the `destinations` it returns. Then `start_run(source, destination)`.
   Sourcing tools refuse any other source, and listing tools any other destination, until a new `start_run`.

## Where the bets live
Bets, tried variants and Modal work are in S3 behind a Lambda (`harness/store.py`, `bets_lambda/`), shared live by every
laptop and the nightly run: the tools read and save there, nothing to commit or pull. A save sends only the fields it
changed, so sessions can run side by side. From a script use `bets.load()` and `bets.edit()`. If a tool says the bets
store failed, stop listing and tell Varun: a listing that can't be saved would be live but unknown to us. After each
batch, refresh the tracker dashboard (see "The tracker" below) so it shows the batch.

## Several computers at once
A run claims a product, with all its variants, before pulling it (`harness/claims.py`), so other computers pass it over.
`next_batch`, `sibling_batch` and `enhance_candidates` claim; saving and listing tools refuse a product another computer
holds: skip it. Claims free up 12 hours after that computer's last batch, save or listing. `claims_now` shows who has
what. "too old to source products": `git pull` and restart Claude Code on that computer. `.laptop` is the computer's id:
never copy it to another one.

## CJ Dropshipping products
Source `cj`, destination `nayaglobal+amazon_in_eshwar`: new products only, pulled from CJ (`CJ_API_KEY` in `.env`), pushed to
Nayaglobal first (it works out its own FOB price and gives the ids), then to Amazon with that price and id. Same steps as a
selection run, with these differences:
- `next_batch` leaves out products on Nayaglobal's unchecked list. CJ products already there, whoever added them, may not be
  clean: they are handled separately, never through this source. `nayaglobal` searches 1688 only.
- The ids and ASP it returns are CJ's, for choosing only. Nayaglobal's price came to about a third more than CJ's.
- After the photos (step 4) and demand (step 5), before `save_photo_verdict`: `cj_variants(product_id)`, look at the sheet of
  every variant, then `push_nayaglobal`. Buyers on Nayaglobal see the result: no Amazon brand in the title or on images.
  From there use the Nayaglobal ids it returns: `save_photo_verdict`, `save_demand`, `list_bet`.
- `NOT_FINISHED`: the push failed after several tries and buyers may see the supplier's own photos. Run the same `push_nayaglobal`
  again; if it still fails, tell Varun which product.
- `NEEDS_CHECKING` (Nayaglobal already had it), `RESTRICTED` or `NOT_MATCHED`: drop the product. Its ASP can now be over the
  Rs 3,000 cap: it stays on Nayaglobal and `list_bet` refuses it for Amazon.

## Whose Claude account listed a bet
`list_bet` and `enhance_bet` save `claude_account` (name and email) on the bet, read from the Claude Code sign-in on that
laptop. `bets_summary` counts live bets per account; the tracker shows the name only, as guests can read it. Bets
listed before 23 Dec 2026 have none: never guess whose they were.

## Answering "how's my bet doing?"
`bets_find` (number, variant id, SKU, ASIN or title words) or `bets_summary`. Report state, days live, visits,
orders, cancels and the notes saying why we bet. Don't guess numbers; they come from SP-API nightly.

## A selection run (always end with 500 or more viable bets, never fewer)
0. Siblings first: `sibling_batch(product_ids, size)` fetches the untried variants (other colours, sizes, sets) of
   products already live. Their kind already passed demand and the rules, and the live listing gives the text to copy
   (attributes from `required_attributes`, which can ask more than older listings carry). It gave 198 of 200 bets in
   December 2026; go to new terms (step 1) when siblings run dry.
1. `selection_plan` first: take kinds from its `focus` (their terms and why) before anything else, never a kind on its
   `avoid` list, and keep `later` for its dates. Pick a category and its search terms; write why in `runs/<date>-plan.md`. One term per kind of product
   ("car cleaning brush", not "car accessories"), kinds that sell big on Amazon.in.
   `search_check(terms)` first: drop a term whose titles are mostly other kinds of product (Nayaglobal's search is
   loose) or that finds only a handful; try a more specific wording instead.
2. `next_batch(terms, 50)`: the script first skips terms on the avoid list or whose buyers mostly want delivery within
   2 days (`sqp` in `terms`: Amazon's search figures, what shoppers paid and our own clicks and carts), then checks the
   rest with Keepa and skips terms selling under `min_monthly` (1,000) a month (`terms` and `skipped` say why), shares the 50 across the rest, skips every variant in
   the tried list, fetches the next ones, prices them (a size in the options like "55*15*28" counts for weight),
   drops price (ASP >= 3000), weight, banned kinds, protected brands, fewer than 3 photos and existing bets, records every variant it saw
   in the tried list, and returns only the survivors. Their photos come back cleaned (OCR on Modal): Chinese off the
   product translated and written back in English (`translated`: look at each, drop garbled or misspelt ones), photos
   with Chinese on the product dropped (`dropped` says why), photos
   showing only another variant's colour recoloured locally to this variant's colour (`recoloured`; plain parts only,
   or dropped), everything upscaled to 1600 px. `text` is all text read off the photos, Chinese with its English. `short` means fewer than 4
   photos are left. 
3. Text check each survivor against the rules: drop what breaks one (batteries, wireless, mains without BIS, worn
   jewellery, famous designs, children's toys; pet toys are fine). Read `text` for brand names (the supplier's, a
   protected brand, `check_logo`): one there drops the product. If `dropped` shows Chinese on the main photo's product,
   look: Chinese printed on the product itself drops it.
4. Photos, per variant: look at the sheet `next_batch` returned (Read the image).
   - Any brand logo (including `check_logo`'s name) on product, print or packaging: drop the product.
   - Photos don't show this variant: drop the variant. Chinese printed on the product itself: drop.
   - Chinese the cleaning missed, or a smudge where it painted text out: `photo_grid`, then `prep_photo` with
     inpaint boxes or a crop, or drop that photo.
   - Main: a photo in `already_white` goes through `prep_photo(mode="pad")`; otherwise `mode="cutout"`.
     `check_main` must return []. Look at every built image yourself.
   - `recoloured` photos: compare each with the variant's own photo. The same part must carry the colour, with no
     trace of the old colour (shadows, edges); drop any that look off. Say "recoloured image" in the notes (R14/R16).
   - In use (R70, R97): add the best 1-2 lifestyle photos with `inuse_photo` (caption what's happening) and one
     how-it-works image with `steps_photo` (2-4 numbered steps cut from real in-use photos). They may show another
     colour of the product: pass `shown_in`. Lifestyle photos beat drawn images; look at each one built.
   - No real or recoloured photo of the sold colour: drop the variant. (`ai_edit` recolouring is not implemented yet: no
     OpenRouter key. When it is, use it from the real photos, say which part carries the colour, then
     pad it and say "AI-edited image" in the notes. The spend cap stops it at $10.)
   - Short of 4 good images (`short`): draw more from real data. `size_photo` with dimensions you checked (the
     description's 尺寸, a figure on a photo; the API's are often the package), the height arrow only on a side-on
     photo. `box_photo` with what the description says is in the box. `features_photo`: 2-4 close-ups cropped from
     the real photos, each framing one whole detail (not a straight cut across the product), captioned only with what
     the photos or description back up. Look at each. Still fewer than 4: drop. No dimensions anywhere is never a
     reason to drop: skip the size image and list with the weight.
     Otherwise `save_photo_verdict(variant_id, [main, ...], notes)`.
   - Anything Varun should look at (estimated dimensions, weight or price doubt, near-duplicate listings, unsure
     pack count): `check_bet(ids, note)`. It shows under "To check" on the tracker. Estimate missing dimensions from
     the photos and flag them; never drop for it.
5. Demand, last and only for survivors (Keepa is slow: one search per product, share terms across similar ones; the
   batch term's figures cover products that match it; search again only when a product is a different kind):
   `demand(term)`. Our formula prices us above competitors, so "cheaper" is never the reason. Bet when the kind sells
   about 500 a month or more on Amazon.in (e.g. 1,050/month at Rs 621 against Rs 149-579 is a bet), or fills a niche
   with little supply. Drop only what barely sells.
   A variant's `dearer` says its ASP is well above what shoppers paid on its term: `check_bet` it as a price doubt.
   `save_demand(ids, notes)` with the reasons: sellers, monthly units, best rank, our ASP against theirs.
6. `required_attributes(product_type)` lists what Amazon needs beyond what `list_bet` fills: put each in `extra`.
   `list_bet(variant_id, draft)`: title (starts with the brand: BLUETAILS animal products, BLUEGEARS car and bike,
   BlueSailor everything else), 5 bullets, ~1,000-character description, search terms, HSN, `product_type`,
   and `extra` for colour, size, dimensions. Fix preview errors and call again.
   When Nayaglobal's weight looks wrong (1 g, exactly 50 g: placeholders), put the `weight_g` an image shows
   in the draft, or `package_cm` ([l, w, h] packed, as an image shows it), with `weight_source` naming that image. Never
   price on an estimate: with no figure on any image, keep Nayaglobal's weight and `check_bet` it. Volumetric
   pricing is Varun's choice for absurd weights. A weight or size on Nayaglobal's images (photos, description size tables) always beats the API's,
   up or down (R96): put it in `weight_g`; for live bets, `reprice(bets, weight_g, source)`. `list_bet`
   refuses anything at Rs 3,000 or more or 2 kg or more, and shows
   the override under "Prices Claude changed" on the tracker, where Varun can revert it.
7. Variation families: after listing, variants of one product at the same price go under one Amazon parent:
   `make_family(variant_ids, parent_variant_id, parent_title)`. Pick the variant with the best photos as the
   parent; parent_title is its title without the colour or size. List them with one product type and a colour,
   size or style (a design, e.g. bookmark shapes) that differs, or Amazon can't group them. A supplier group photo showing colours the family doesn't sell
   is cropped to the sold ones, or replaced in every child by `family_photo(parent_sku)` (R99).
8. Repeat from 1 with new terms until at least 500 bets are live.

## Changing course: `rules/selection.json`
The volatile part of selection, meant to change often and without code: edit the file and the next call uses it (no
restart). `focus` (kinds to source now, with terms, why, optional `from`/`until` dates), `avoid` (kinds to skip, with
why and `lift_when`), `max_fast_share` (skip a term when more than this share of its orders came within 2 days, once it
has `min_orders_for_fast_share` orders) and `price_vs_paid` (when `dearer` fires). It holds what the latest analysis
found; change it when a new analysis, a season or Varun says so, and put the date in `updated`. After each batch add
what it taught to `lessons` (what dropped and why, which search wordings work), and fix what can be checked in code.
The figures come from Amazon's Search Query Performance CSVs in `statistics/` (Brand Analytics, monthly, per brand):
drop new months in and they are read at once.

## Adding images to live bets
`add_photos(variant_id, photos, notes)` appends images (built with `inuse_photo` / `steps_photo`) to a listing that
is already live, up to 9 in all. `set_photos(variant_id, photos, notes)` replaces them all (to crop or drop one, R99);
the family's parent follows when it was made from that variant.

## Enhance bets
`enhance_candidates` lists listings with visits but no orders. Rebuild from the Nayaglobal photos when the product
is there (R79), keep the listing's brand (R94), then `enhance_bet(sku, product_type, patches, notes)`.

## The tracker
Dashboard artifact https://claude.ai/artifact/AZf9YBjBQYTjq1SJSpwgK9 (slug 4d718ec0-b48f-45b3-8d85-093b9a15a458).
Its page source is `tracker-page/index.html` (stored in the artifact as `files/index.html`). It reads two attached
JSON files, not a live source: Pradyun opens it as a guest from outside the claude.ai organisation, and guests get no
live connector data (it showed them only dashes). Everyone who can open the tracker can read the whole files. To refresh it:
1. `uv run python nightly.py` writes `tracker/sheet.json` (header row + one row per bet).
2. `upload_asset` it to the slug above as `bets.json`.
3. `db_get` `datasets/bets`, then `db_write` `update` with its `ifVersion`: `source.url` (the `/_blob/...` the upload gave)
   and `updated.at` (now, UTC ISO). `usage` works the same from `tracker/usage.json` (the rows of `claude_usage`).

Price reverts: the tracker's "Prices Claude changed" table lets Varun ask to put a bet back on Nayaglobal's weight. At
the start of a working session, `db_list` the tracker (slug above) collection `data/price_reverts`; for each document
without `done`, call `revert_price([bet])`, then `db_write` merge `{"done": "<date>"}` on it.

## Claude usage (keep it low)
At the end of a working session call `listing_costs` (saves each bet's Claude tokens, per-field tokens and Modal USD;
then refresh the tracker), and `claude_usage` and write its rows to `tracker/usage.json` and
upload it ("The tracker" above); the tracker shows spend per day and per live bet from it. Ways to spend less:
- Do bulk work in scripts, not one tool call per product: Claude should only look at photo sheets and decide.
- Start a fresh session per batch of about 50 variants; a long conversation re-reads its whole history on every request.
- Use Sonnet for selection batches; keep Opus for design and reviews.
