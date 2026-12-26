# Product claims: several computers sourcing at once

**Why:** a batch was recorded in `tried` only after it was fully fetched, and per variant, so two computers searching at
the same time could pull the same product. If one computer works on A, B and C, no other may pull them.

**Approaches:** a lock file per laptop (can't see other laptops), splitting search terms by hand (two terms find the same
product), or claims in the shared store. Varun picked the claims on 26 Dec 2026.

**Design**
- `claims.json.gz` next to the bets: `{id: {laptop, name, account, until}}`. The id is a product id (CJ's own until it is
  pushed, then Nayaglobal's) or, for an existing listing being reworked, its SKU.
- The Lambda's `claim` action gives a free or expired id to the laptop asking and returns `mine` and `taken`. S3 refuses a
  write onto a copy that changed since it was read, so two laptops can't both get one. Any claim restarts the 12 hours of
  everything that laptop holds. Expired claims are removed then.
- `next_batch` and `sibling_batch` claim each product before opening it. A search page with a product someone else holds is
  passed over for now but not saved as finished. Sessions on one laptop pick one after the other (`.picking` lock).
- `enhance_candidates` hides listings others hold and claims those it returns.
- `save_photo_verdict`, `save_demand`, `push_nayaglobal`, `list_bet` and `enhance_bet` refuse what another laptop holds.
- A laptop is known by a random id in `.laptop` (git ignored), as two laptops can have the same host name.
- Reading `tried` needs `claims: true` in the request, which old code doesn't send: it is told to run `git pull`.

**Not covered:** `cheap_funnel` doesn't claim (it reads up to 5,000 variants); `save_photo_verdict` does. Old code can still
list bets that are already queued.
