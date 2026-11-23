# Flow C: Ad Library Research

Finds winning products by pulling the ads of the shops on the competitor list (flow B's "Funnelish Competitors" tab) from the Meta Ad Library, checking them against the owner's rules and writing rows for approval. Flow C only **reads** the competitor list; it writes only its own two tabs. The full plan, approved by the owner on 23 Nov 2026, is [`PLAN.md`](PLAN.md).

## Build progress (plan section 8)

| Step | What | State |
|---|---|---|
| 1 | Receiver: `competitor_list/comp_receiver.gs` version 3 (results tab, activity log, colour for new shops) | Done: published by the owner on 23 Nov; both tabs created (empty). |
| 2 | Flow B: "Added on" and "Tier" columns (`competitor_list/tier.py`, `fill_added_tier.py`, hooks in `bulk_competitors.py` and `run_chain.sh`) | Done 23 Nov with the owner's go: "Added on" (column C) and "Tier" (column G) filled for all 1,907 rows; tiers A 153, B 233, C 189, D 1,332. |
| 3 | Page picker (`pick_pages.py`, reads only) | Done 23 Nov. Dry run: 572 shops due, 5,665 pages (A 151 shops / 1,440 pages, B 232 / 2,908, C 189 / 1,317); D waits (1,330 shops). First: lavira-shop.com, solblom.com, lutanova.com. 5 shops have no page ID: calira-shop.com, ausevia.com (A), kliewe.de (B), elverrashop.com, shoplenura.com (D). |
| 4 | Ad puller (builds on `product_research/meta_search.py`) | Not started |
| 5 | Ad checker (public Ad Library page, Adheart) | Not started |
| 6 | Funnel checker | Not started |
| 7 | Judged step | Not started |
| 8 | Writer and summary | Not started |
| 9 | Test run (tier A first, stops at 10 rows) | Not started |

## Sheet tabs (competitor spreadsheet, receiver `comp_receiver.gs`)

- **"Ad Library Research"**: the results, same columns as the "Auto PR" tab plus **Tier** (after "Proven competitor"). Tick box turns green, dropdowns for Kind, Market(s), Category, Proven competitor, Tier, Original country. Rows are added by Row key; a resend skips rows already there.
- **"Activity log"**: one line per Facebook page checked: Run ID, Date, Shop domain, Facebook page ID, Tier, Ads pulled, Ad 1 candidates, Rows written, Result note, Next check due. A line with the same Run ID and page ID is never added twice.

Receiver steps for flow C: `alr_setup` (creates both tabs right of "Funnelish Competitors"; safe to call again), `alr_rows`, `alr_append`, `alr_set_ads`, `alr_set_fields`, `log_append`. `competitor_list/rx.py` sends them.

## Notes for the next steps

- The headless browser is needed for steps 5 and 6. Chromium is in the cloud computer (`/opt/pw-browsers/chromium`), but the Python package `playwright` is not installed in a fresh session; `competitor_list/meta_status.py` imports it.
