# Amazon bets harness — design

## Why
The Amazon.in store (account "eshwar") gets about 1 order a day. The goal is 100 a day by February 2027.
Instead of listing in bulk, we place 500+ deliberate bets, watch which ones sell, and learn what works.
Bets are experiments: nobody kills them. Winners lead to more bets like them; losers are flagged to Varun.

## Goals
- Pick 500 or more viable Nayaglobal variants and put them live on Amazon.in without human review.
- Enhance existing listings as a second kind of bet (any part of the listing may change).
- Track every bet nightly from SP-API and show it in a tracker page for Varun, Eshwar and Pradyun.
- A terminal Varun can open and ask "how's bet 42 doing?" or "make 200 bets in kitchen storage".

## Non-goals
- Removing listings (not for now).
- Depending on the Sales Engine at runtime. Its rules and excluded kinds are copied into this folder once.
- Approval steps, dashboards with buttons, or killing bets.

## Anti-goals (failure even if it "works")
- Ending a selection run with fewer than 500 viable bets.
- Listing anything with another company's brand or logo, or Chinese printed on the product itself.
- Burning Keepa (starter plan, slow) on products another check would have dropped.
- Big, clever code. KISS, DRY, no long comments or docstrings.

## Approaches considered
- **A. Claude Code in this folder is the harness (picked).** A small Python MCP tool server plus a nightly job;
  Claude does the judgement work (category choice, photo checks, writing listings, editing images). Least code.
- B. Standalone Agent SDK app: same tools, but rebuilds chat and sessions Claude Code already gives.
- C. Plain CLI with fixed commands: can't answer free-form questions, and still needs a model for listings and images.

## Decided by Varun
- **A bet** is one Nayaglobal variant. Kinds: `new` (list it) and `enhance` (rework an existing listing). Split is Claude's call.
- **Price:** x = Nayaglobal price in RMB, y = chargeable kg = max(actual kg, L×W×H cm / 5000).
  SV = (21.87x + 1698y + 97) × 1.2441; margin = 100 if SV < 500 else 70; ASP = (SV + margin) × 1.25.
  Example: ¥20, 0.5 kg → SV ₹1,721 → ASP ₹2,239.
- **Funnel**, cheapest first, Keepa last. Start from about 5,000 candidate variants in a category Claude picks:
  1. ASP < ₹3,000 (also caps chargeable weight near 1 kg; the 2 kg limit stays as a backstop).
  2. Excluded kinds (copied regexes) and brand/character words in the title.
  3. The copied rules, checked against title and specs.
  4. Photos, checked by Claude: any brand logo → drop the product; photos don't match the variant → drop the variant;
     Chinese text off the product → erase it or drop that photo; Chinese on the product → drop; under 4 good photos → drop.
  5. Keepa demand on what's left. Our formula always prices us above competitors, so "cheaper" is never the test.
     A variant passes when it fills a niche (few similar products on Amazon.in, little supply) or the kind of product
     sells in big numbers anyway. Claude judges each one and writes its reasoning (sellers, monthly units, rank,
     our price vs theirs) into the bet's notes, so later we can see which reasons led to sales.
  If fewer than 500 survive, pull more candidates and repeat until there are 500 or more.
- **Listings** go live without review: stock 1, handling time 25 days. Images are edited by the harness
  (Chinese text removed, white main background). 4 good images are enough; never drop a viable product for lacking 6.
- **Success:** orders arriving that aren't cancelled. Market data always from SP-API.
- **Winners:** the harness adds similar products as new bets on its own.
- **Credentials:** copied from `~/base/Sales-Engine/.env` (Nayaglobal, Keepa, SP-API for eshwar).

## Shape
- `harness/` Python package, one small module per outside thing: `nayaglobal.py`, `keepa.py`, `amazon.py` (SP-API),
  `price.py`, `rules.py` (copied rules + excluded kinds), `bets.py` (reads and writes `bets.json`), `images.py`.
- `server.py`: MCP server exposing those as tools to Claude Code.
- `select.py`: runs funnel steps 1–3 and 5 in bulk; step 4 and listing writing are done by Claude through the tools.
- `nightly.py`: pulls SP-API orders, cancellations and traffic per bet, sets each bet's state
  (waiting / winning / flagged), queues similar-product bets for winners, and republishes the tracker.
- `CLAUDE.md`: the bet rules above, so a session knows how to answer and act.
- Tracker: a private Claude artifact, a dashboard of all bets (kind, category, ASP, live date, visits, orders,
  cancels, state), shared by Varun with Eshwar and Pradyun.

## Added 21 Dec 2026 (decided by Varun)
- Toys: only children's toys (HSN 9503) are excluded; products made for animals, pet toys included, are allowed (BLUETAILS).
- Guards: a listing publishes only with a saved photo verdict and demand notes, a main image that passes the automatic
  check, and a clean Amazon validation preview. Every enhance saves the old listing first. No wave pacing.
- Losers show only in the tracker artifact.
- Images: adapt Pradyun's local tools from `alaiy-tech/ai-native-alaiy-commerce/listing_tools` (prep_image, grid,
  contact_sheet, qa_mains, ai_image) and his image rules. The paid AI edit (OpenRouter) is used for recolouring,
  with a spend cap (default $10 total, set by AI_IMAGE_CAP_USD) and every call logged.

## Left to the builder (Claude's calls, flagged for Varun to check)
- **Brand (decided by Varun):** animal/pet products → BLUETAILS; car and bike accessories and parts → BLUEGEARS;
  home decor and everything else → BlueSailor. Any SKU in the account may be enhanced, whatever its format.
- **Main image:** use a Nayaglobal photo that already has a white background (often photo 4 or 5) before editing one.
- **When a bet is judged:** a new bet is "waiting" for its first 30 days live; "winning" once it has an order that
  wasn't cancelled; "flagged" after 30 days live with none.
- **Image editing tool:** chosen at plan time; must erase text and put the main photo on white without visible edits.
- **Split of the 500:** start with mostly `new` bets (around 400) and around 100 `enhance` bets on existing listings
  that get visits but no orders.
- **Nightly job (decided by Varun):** a cloud Claude scheduled routine. So the bets can't live only on this Mac:
  this folder becomes a private GitHub repo, the bets are one `bets.json` file in it, the routine clones it,
  runs `nightly.py`, commits the update and republishes the tracker. Credentials go in the cloud environment's secrets.
