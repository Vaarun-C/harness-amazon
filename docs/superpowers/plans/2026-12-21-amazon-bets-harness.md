# Amazon Bets Harness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Claude Code harness in this folder that picks 500+ Nayaglobal variants, lists or enhances them on Amazon.in as bets, and tracks every bet nightly.

**Architecture:** Small Python modules, one per outside service, exposed to Claude Code as tools by one MCP server. Bulk, cheap work (price, text filters, Keepa) is code; judgement (category, photos, listing copy, demand verdict) is Claude, guided by `CLAUDE.md`. Bets live in `bets.json` in this repo; a cloud scheduled routine runs `nightly.py`, commits, and republishes the tracker.

**Tech Stack:** Python 3.12 via `uv`, `httpx`, `mcp` (FastMCP), `boto3`, `opencv-python-headless`, `rembg` + `onnxruntime`, `Pillow`, `pytest`.

**Spec:** `docs/superpowers/specs/2026-12-21-amazon-bets-harness-design.md`

## Global Constraints

- KISS, DRY, no docstrings, a comment only where something is non-obvious.
- Credentials only from `.env` (never committed): `NAYAGLOBAL_API_KEY`, `KEEPA_API_KEY`, `ESHWAR_CLIENT_ID`, `ESHWAR_CLIENT_SECRET`, `ESHWAR_REFRESH_TOKEN`, `ESHWAR_SELLER_ID`, plus `S3_BUCKET` and AWS credentials. Parse `.env` as `KEY=VALUE` lines; never `source` it (values contain shell characters).
- Nayaglobal: `POST https://api.nayaglobalshop.com/v1{path}`, `Authorization: Bearer <key>`, body always includes `{"destination": {"country": "IN"}}`. Paths: `/products/list` (`query`, `page`, `page_size`) → `data.products`, `data.page.has_more`; `/products/detail` (`product_id`) → `data.product` with `variants[]` of `{id, options, image, price{amount, currency:"usd"}, weight_kg, dimensions{length,width,height}|null}`.
- Price: RMB = USD × 7.2. chargeable_kg = max(weight_kg, L×W×H/5000) (dimensions missing → weight_kg; weight missing → drop variant). SV = (21.87·RMB + 1698·kg + 97) × 1.2441; margin = 100 if SV < 500 else 70; ASP = round((SV + margin) × 1.25). Keep ASP < 3000 and kg < 2.
- Amazon.in marketplace `A21TJRUUN4KGV`, SP-API host `https://sellingpartnerapi-eu.amazon.com`, Keepa `domain=10`.
- New listings: stock 1, handling time 25 days, SKU = Nayaglobal variant id. Brand by category: animal/pet products and pet toys → `BLUETAILS`; car and bike accessories and parts → `BLUEGEARS`; home decor and everything else → `BlueSailor`. Listings declare the barcode exemption (`supplier_declared_has_product_identifier_exemption`), confirmed by Amazon's validation preview.
- Any SKU in the account may be enhanced, whatever its format (Varun, 21 Dec 2026). The copied rule R78 is left out.
- Bet = one variant. `kind` ∈ `new`, `enhance`. `state` ∈ `queued`, `live`, `waiting`, `winning`, `flagged`, `failed`. Bets are never deleted or killed.
- Judging: `winning` once it has ≥1 order not cancelled; `flagged` after 30 days live with none; else `waiting`.
- Toys: the toys exclusion means children's toys (HSN 9503). Articles identifiable as made for animals, pet toys included, are outside 9503 (Chapter 95 note) and are allowed, under `BLUETAILS`.
- Publish guards: `list_bet` refuses unless the bet already has a saved photo verdict and demand notes, the main image passes `images.qa_main`, and Amazon's validation preview returns no errors. `enhance_bet` saves the current listing to `snapshots/<sku>-<date>.json` before changing it. No wave pacing (Varun is working with Amazon on limits).
- Losers are only shown in the tracker artifact; no Slack message.
- Every bet carries `notes`: Claude's demand reasoning (sellers, monthly units, rank, our ASP vs theirs).
- A selection run ends with ≥500 viable bets; start from ~5,000 candidate variants.

## Review Focus

- A variant with no dimensions or a box much bigger than the product → chargeable weight uses what exists; never crashes (test in Task 1).
- Keepa out of tokens mid-run → waits and resumes, never drops a variant as "no demand" (test in Task 5).
- A Nayaglobal product gone or a variant removed since selection → bet marked `failed` with the reason, never switched to another variant (test in Task 6).
- An order cancelled after a bet was marked `winning` → bet goes back to `waiting`/`flagged` (test in Task 7).
- Running selection twice → no duplicate bets for the same variant id (test in Task 3).

---

### Task 1: Project setup, config and price

**Files:**
- Create: `pyproject.toml`, `harness/__init__.py`, `harness/config.py`, `harness/price.py`
- Test: `tests/test_price.py`

**Interfaces:**
- Produces: `config.env(name: str) -> str` (reads `.env` once, then `os.environ`); `price.chargeable_kg(weight_kg: float, dims: dict | None) -> float`; `price.asp(usd: float, kg: float) -> int`; `price.viable(variant: dict) -> tuple[bool, str]` (reason when not viable; adds `kg` and `asp` to the variant).

- [ ] **Step 1: Write the failing tests**

```python
def test_asp_matches_spec_example():
    assert price.asp(20 / 7.2, 0.5) == 2239

def test_margin_switches_at_500():
    assert price.asp(0, 0) == round((97 * 1.2441 + 100) * 1.25)

def test_volumetric_beats_actual():
    assert price.chargeable_kg(0.2, {"length": 40, "width": 30, "height": 10}) == 2.4

def test_missing_dims_uses_weight():
    assert price.chargeable_kg(0.3, None) == 0.3

def test_viable_reasons():
    assert price.viable({"price": {"amount": 30}, "weight_kg": 0.5, "dimensions": None}) == (False, "asp>=3000")
    assert price.viable({"price": {"amount": 1}, "weight_kg": None, "dimensions": None}) == (False, "no weight")
```

- [ ] **Step 2: Run** `uv run pytest tests/test_price.py -v` → FAIL (module missing)
- [ ] **Step 3: Implement** `pyproject.toml` (deps above, pytest dev dep, Python 3.12), `config.py`, `price.py` with the constants from Global Constraints.
- [ ] **Step 4: Run** `uv run pytest tests/test_price.py -v` → PASS
- [ ] **Step 5: Commit** `git add -- pyproject.toml uv.lock harness tests && git commit -m "price formula and config"`

### Task 2: Rules and text filters

**Files:**
- Create: `harness/rules.py`, `rules/rules.md`, `rules/excluded.json`
- Test: `tests/test_rules.py`

**Interfaces:**
- Produces: `rules.text_reject(title: str) -> str | None` (name of the matched exclusion, else None); `rules.rules_text() -> str` (contents of `rules/rules.md`, for Claude).

- [ ] **Step 1: Copy the rules.** Export every active Sales Engine rule (all kinds) once into `rules/rules.md`, one rule per bullet with its id. Copy `stock_exclude` and `exclude_kinds` regexes into `rules/excluded.json` as `{name: regex}`, plus `"brand"`: a regex of protected brand and character names from those lists.
- [ ] **Step 2: Write the failing tests**

```python
def test_rejects_excluded_kinds():
    assert rules.text_reject("Rechargeable LED desk fan") in {"bis", "battery"}
    assert rules.text_reject("Hello Kitty lunch box") == "brand"
    assert rules.text_reject("Gold necklace for women") == "jewellery"

def test_keeps_plain_product():
    assert rules.text_reject("Silicone pet bowl, non-slip") is None

def test_pet_toys_allowed_kids_toys_not():
    assert rules.text_reject("Dog chew toy, rope ball") is None
    assert rules.text_reject("Cat teaser toy with feather") is None
    assert rules.text_reject("Building blocks toy set for kids") == "toys"

def test_magnifying_glass_not_breakable():
    assert rules.text_reject("Magnifying glass for reading") is None
```

- [ ] **Step 3: Run** → FAIL. **Step 4: Implement** with Python `re` (the regexes use lookbehinds that `re` supports). **Step 5: Run** → PASS. **Step 6: Commit.**

### Task 3: Bet store

**Files:**
- Create: `harness/bets.py`, `bets.json` (starts as `[]`)
- Test: `tests/test_bets.py`

**Interfaces:**
- Produces: `bets.load(path="bets.json") -> list[dict]`; `bets.save(items, path)`; `bets.add(items, bet: dict) -> bool` (False if `variant_id` already present); `bets.update(items, variant_id: str, **fields)`; `bets.find(items, text: str) -> list[dict]` (by bet number, variant id, ASIN or title words).
- Bet fields: `n` (1-based number), `variant_id`, `product_id`, `kind`, `state`, `category`, `title`, `asin`, `asp`, `kg`, `notes`, `created`, `live_on`, `orders`, `cancels`, `visits`, `history` (list of `{date, state, orders, cancels, visits}`).

- [ ] **Step 1: Write the failing tests** — `test_add_numbers_bets` (`n` goes 1, 2); `test_add_refuses_duplicate_variant` (second add of same `variant_id` returns False, length stays 1); `test_find_by_number_and_title`; `test_save_load_roundtrip` (in `tmp_path`, JSON sorted and indented so git diffs read well).
- [ ] **Step 2–4:** run (FAIL), implement, run (PASS). **Step 5: Commit.**

### Task 4: Nayaglobal client and cheap funnel

**Files:**
- Create: `harness/nayaglobal.py`, `harness/funnel.py`
- Test: `tests/test_funnel.py`

**Interfaces:**
- Consumes: `config.env`, `price.viable`, `rules.text_reject`.
- Produces: `nayaglobal.call(path: str, body: dict) -> dict`; `nayaglobal.search(query: str, pages: int) -> list[dict]` (list rows); `nayaglobal.variants(product_id: str) -> list[dict]` (each variant merged with `product_id`, `title`, `category`, `images`, `brand`); `funnel.cheap(queries: list[str], target=5000) -> dict` returning `{"kept": [variant...], "dropped": {reason: count}}` and writing `runs/<date>-cheap.json`.

- [ ] **Step 1: Write the failing tests** (monkeypatch `nayaglobal.call` with fixture dicts shaped like Global Constraints):
  - `test_cheap_drops_by_reason`: one over-price, one excluded title, one with brand set, one good → kept has 1, dropped counts `asp>=3000`, `bis`, `branded`.
  - `test_cheap_stops_at_target`: with `target=3`, no more detail calls after 3 kept.
  - `test_cheap_skips_existing_bets`: a variant already in `bets.json` is not kept.
- [ ] **Step 2–4:** FAIL, implement (search pages until `has_more` false or target reached; a product with non-null `brand` not in the "no brand" set is dropped as `branded`), PASS.
- [ ] **Step 5: Live check:** `uv run python -c "from harness import funnel; print(funnel.cheap(['silicone kitchen'], 50)['dropped'])"` prints reason counts and ≥1 kept.
- [ ] **Step 6: Commit.**

### Task 5: Keepa demand facts

**Files:**
- Create: `harness/keepa.py`
- Test: `tests/test_keepa.py`

**Interfaces:**
- Produces: `keepa.demand(term: str) -> dict` = `{"term", "sellers": int, "monthly_sold": int, "best_rank": int | None, "prices": [int], "top": [{asin, title, price, monthly_sold, rank}]}` (top 10 by `monthlySold`, prices in ₹). Claude reads this to judge; code never decides demand.

- [ ] **Step 1: Write the failing tests:** `test_demand_summarises` (fixture of 3 Keepa products → totals and sorted top); `test_waits_when_out_of_tokens` (first reply has `tokensLeft < 0` and `refillIn` 10 ms, second succeeds → result returned, one sleep made, never an empty result).
- [ ] **Step 2–4:** FAIL, implement with `GET https://api.keepa.com/search?type=product&domain=10&term=...&stats=90`, sleeping `refillIn` ms on token shortage. PASS.
- [ ] **Step 5: Commit.**

### Task 6: Images and Amazon (SP-API)

**Files:**
- Create: `harness/images.py`, `harness/amazon.py`
- Test: `tests/test_images.py`, `tests/test_amazon.py`

**Interfaces:**
- Produces:
  - `images.fetch(variant: dict) -> list[str]` (downloads all product photos to `work/<variant_id>/` and returns paths, for Claude to look at)
  - Image code is adapted (copied and trimmed, not imported) from Pradyun's `alaiy-tech/ai-native-alaiy-commerce/listing_tools`: `prep_image.py`, `grid.py`, `contact_sheet.py`, `qa_mains.py`. Their image rules (`.claude/skills/amazon-listing-pipeline/references/amazon_india_rules.md`, section 1) are copied into `rules/images.md`.
  - `images.sheet(paths: list[str]) -> str` (one numbered collage of all photos, so Claude reviews a variant in one look)
  - `images.grid(path: str) -> str` (10% labelled grid overlay, so Claude reads crop and inpaint boxes as fractions)
  - `images.prep(src: str, out: str, mode: str = "cutout", crop: list[float] | None = None, inpaint: list[list[float]] = []) -> dict` (Telea inpaint of fraction boxes, then `pad` for a photo already on white, or `cutout` with rembg `isnet-general-use` and stray-blob removal; 1600×1600, 85% fill; returns `border_pure_white`, `upscale`, warnings). Nayaglobal often has a white-background shot as photo 4 or 5: that one becomes the main with `mode="pad"` before any cutout is tried.
  - `images.qa_main(path: str) -> list[str]` (issues: `cut_off`, `tight`, `small`, `flat_cut_*`, `ragged_edge`, `not_white`; empty list = pass)
  - `images.ai_edit(prompt: str, refs: list[str], out: str) -> dict` (adapted from their `ai_image.py`: OpenRouter image edit grounded on real photos, default model `google/gemini-3.1-flash-image`, key `OPENROUTER_API_KEY`; every call logged to `logs/ai_image.jsonl` with cost; refuses once the logged total would pass `AI_IMAGE_CAP_USD`, default 10). Used for recolouring when no real photo of the sold colour exists; the result goes through `prep(mode="pad")` and the bet's notes say the image is AI-edited.
  - `images.upload(paths: list[str]) -> list[str]` (S3 put + 7-day presigned URLs)
  - `amazon.call(method, path, params=None, json=None) -> dict | None` (LWA token cache, 429 retry)
  - `amazon.brand(category: dict, title: str) -> str` (one of the three brands per Global Constraints)
  - `amazon.product_type(keywords: str) -> str`
  - `amazon.put_listing(sku: str, product_type: str, attributes: dict) -> dict` (returns status and issues)
  - `amazon.listing(sku) -> dict | None`
  - `amazon.patch_listing(sku, product_type, patches) -> dict`
  - `amazon.orders_since(date) -> list[dict]` (`{sku, order_id, status}` per item; cancelled when status `Canceled`)
  - `amazon.traffic(start, end) -> dict[str, int]` (sessions per SKU from `GET_SALES_AND_TRAFFIC_REPORT` by child ASIN, mapped to SKU)
  - `amazon.still_on_nayaglobal(variant_id: str) -> bool` (checked by `list_bet` first; False → bet `failed`, never another variant)
  - `amazon.offer_attributes(asp: int) -> dict` (price, `fulfillment_availability` quantity 1 and `lead_time_to_ship_max_days` 25)

- [ ] **Step 1: Write the failing tests:**
  - `test_inpaint_removes_box`: a white image with a black rectangle, `prep(..., mode="pad", inpaint=[[0.4,0.4,0.6,0.6]])` → mean pixel in the box > 240.
  - `test_pad_makes_white_square`: an off-centre object on white → 1600×1600, `border_pure_white` True.
  - `test_qa_main_flags_cut_off`: an object touching the edge → `"cut_off"` in `qa_main`; a centred object at 85% → `[]`.
  - `test_offer_attributes`: quantity 1, lead time 25, price equals ASP, marketplace `A21TJRUUN4KGV`.
  - `test_put_listing_marks_gone_variant` (in `test_amazon.py`, using a helper `amazon.still_on_nayaglobal(variant_id) -> bool` with `nayaglobal.call` mocked to lack the variant → False).
- [ ] **Step 1b:** `test_ai_edit_stops_at_cap`: a log totalling $9.95 and cap 10 → refused before any HTTP call.
- [ ] **Step 2–4:** FAIL, implement, PASS.
- [ ] **Step 5: Live check:** one real variant through `put_listing` in validation-preview mode returns no errors for each of the three brands. If Amazon refuses a brand or the exemption, stop and ask Varun.
- [ ] **Step 6: Commit.**

### Task 7: Judging bets

**Files:**
- Create: `harness/judge.py`
- Test: `tests/test_judge.py`

**Interfaces:**
- Produces: `judge.state(bet: dict, today: date) -> str`; `judge.apply(items, orders: list[dict], traffic: dict[str, int], today) -> list[dict]` (updates counts, appends a `history` row, returns the bets whose state changed).

- [ ] **Step 1: Write the failing tests:** `test_waiting_before_30_days`; `test_flagged_after_30_days_without_orders`; `test_winning_on_good_order`; `test_cancelled_order_doesnt_count`; `test_winning_reverts_when_order_cancelled_later` (Review Focus); `test_queued_and_failed_untouched`.
- [ ] **Step 2–4:** FAIL, implement, PASS. **Step 5: Commit.**

### Task 8: MCP tool server and CLAUDE.md

**Files:**
- Create: `server.py`, `.mcp.json`, `CLAUDE.md`
- Test: `tests/test_server.py`

**Interfaces:**
- Consumes: everything above.
- Produces MCP tools (thin wrappers, no logic of their own): `cheap_funnel(queries, target)`, `variant_photos(variant_id)`, `photo_sheet(paths)`, `photo_grid(path)`, `prep_photo(src, mode, crop, inpaint)`, `check_main(path)`, `ai_edit(prompt, refs)`, `save_photo_verdict(variant_id, verdict, notes)`, `demand(term)`, `rules()`, `product_type(keywords)`, `list_bet(variant_id, listing)` (refuses without a saved photo verdict, demand notes and a passing `check_main`; runs Amazon's validation preview and stops on errors; then uploads images, puts the listing, sets `live` or `failed` with Amazon's issues), `enhance_bet(sku, patches, notes)` (saves a snapshot of the listing first), `enhance_candidates(limit)` (any listing in the account with visits but no orders in 30 days), `add_bet(...)`, `bets_find(text)`, `bets_summary()` (counts by state, kind, category; orders/day trend).
- `CLAUDE.md` spells out the selection run in order: pick categories → `cheap_funnel` to ~5,000 → rules check on text → photos (logo → drop product; mismatch → drop variant; Chinese on product → drop; Chinese elsewhere → `prep_photo` inpaint or crop, or drop photo; <4 good photos → drop) → `demand` → verdict written into `notes` (niche with little supply, or big sales; never "cheaper") → list. Repeat until ≥500 viable. Plus how to answer "how's bet 42 doing?" from `bets_find`.

- [ ] **Step 1: Write the failing tests:** `test_tools_registered` — the server lists exactly the tools above; `test_list_bet_refuses_without_verdict` — no saved photo verdict or empty notes → refused, nothing sent to Amazon; `test_list_bet_stops_on_preview_errors` — preview returns an error → bet `failed`, no live PUT; `test_enhance_saves_snapshot` — a snapshot file exists before the patch is sent.
- [ ] **Step 2–4:** FAIL, implement, PASS.
- [ ] **Step 5: Manual check:** start `claude` in this folder, ask "how many bets do I have?" → answered via `bets_summary`.
- [ ] **Step 6: Commit.**

### Task 9: Nightly job, tracker and cloud routine

**Files:**
- Create: `nightly.py`, `tracker/index.html`, `tracker/data.json` (written by `nightly.py`)
- Test: `tests/test_nightly.py`

**Interfaces:**
- Consumes: `amazon.orders_since`, `amazon.traffic`, `judge.apply`, `bets`.
- Produces: `nightly.run(today) -> dict` (`{"changed": [...], "winners": [...], "flagged": [...]}`), writes `bets.json` and `tracker/data.json`.

- [ ] **Step 1: Write the failing test:** `test_nightly_updates_and_writes_tracker` with `amazon` mocked → `bets.json` updated, `tracker/data.json` has one row per bet plus totals (orders/day last 30 days vs the 100/day goal).
- [ ] **Step 2–4:** FAIL, implement, PASS.
- [ ] **Step 5: Tracker page.** `tracker/index.html` is one self-contained page (data inlined by `nightly.py`): goal line (orders/day vs 100), counts by state, a sortable table of bets (number, title, kind, category, ASP, live date, visits, orders, cancels, state, notes), and a "flagged" list. Publish it as a private artifact; Varun shares it with Eshwar and Pradyun.
- [ ] **Step 6: Cloud routine** via the `schedule` skill: nightly at 02:00 IST, prompt = "Run `uv run python nightly.py`, commit `bets.json` and `tracker/`, push, republish the tracker artifact, then for each winner add up to 3 similar variants as queued bets and list them per CLAUDE.md." Credentials set as the environment's secrets.
- [ ] **Step 7: Commit and push.**

### Task 10: First run of 500 bets

- [ ] **Step 1:** Choose categories (record why in `runs/<date>-plan.md`), run the funnel to ~5,000, then photos and demand per `CLAUDE.md`.
- [ ] **Step 2:** List ~400 `new` bets and ~100 `enhance` bets; continue until ≥500 are `live`.
- [ ] **Step 3:** Verify: `bets_summary()` shows ≥500 bets with `live` or later states, each with non-empty `notes`. Commit and push `bets.json`.
