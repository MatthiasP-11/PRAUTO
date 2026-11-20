# Cloud runtime test: results (2026-11-12, run cse_01QsU3wWQyDTn7qYaDJAs4TD)

This was a read-only cloud routine on this repo, run after the owner added the four secrets to the Default environment and set its network access to Full. It took 107 s.

| Check | Result | Detail |
|---|---|---|
| Repo + syntax | PASS | Python 3.11.18. `catalogue.py`, `sweep.py` and `keys.py` parse. |
| Secrets | PASS | ADTRUFFLE_KEY, CLICKUP_TOKEN, AUTO_PR_URL and AUTO_PR_SECRET are all present. |
| api.adtruffle.com | PASS | Reached; it returns 401 when no key is sent. |
| api.clickup.com | PASS | Reached; it returns 400 when no token is sent. |
| script.google.com | PASS | 200 |
| mynuvira.ch (our own funnel page) | PASS | 200 |
| sicherheitsblog.safe-pro.co (competitor lander) | PASS | 200 |
| **app.afterlib.com** | **FAIL: 403** | Afterlib blocks the cloud's network. Headless Playwright on a share link also never shows `[data-collation-id]`. |
| facebook.com/ads/library | FAIL: 403 | Not needed: v1 uses AdTruffle only. |
| Connectors | PASS | AdTruffle (`get_usage`: pro plan), ClickUp (`filter_tasks`: 100 tasks) and Slack (`read_channel` on #product-research) all work. Gmail, Calendar, Drive and Shopify are also attached. |
| Playwright + Chromium | PASS | `python3 -m pip install playwright` takes about 3 s and `python3 -m playwright install --with-deps chromium` about 32 s. Plain `pip` installs into another Python, so use `python3 -m pip`. |
| Competitor order page price (headless) | PASS | safe-pro checkout read: 2x €35.99, 4x €44.99, 6x €59.99. |

## What this means for the design (do NOT stop on the Afterlib failure)
- Everything the runs need works from the cloud **except Afterlib**. The design must therefore keep Afterlib out of the cloud run.
- Afterlib share links are needed only to recognise ads we already used. Resolve them once, **on the owner's Mac** (where Afterlib works in the Claude app's browser), into a cache file `docs/afterlib_cache.json` with entries {afterlib_id, collation_id, page_id, domain, copy_opening}, and commit it.
  - New Afterlib links are added on the Mac later, as a small occasional step. Each cloud run reads the cache and treats a link that is not in the cache as unknown. Such a row says "Afterlib check: N links not resolved".
  - Measured on the Mac: about 5 s per link. About 3,950 links (2,493 without a domain) means about 3.5 h sequential, or about 40 min in parallel tabs. It is a long step for the Mac and must be timed in the work items.
- Until the cache exists, the run checks used ads by Meta ad id only, plus the Afterlib links whose store domain is known (1,457) by comparing domains. The batch-2 run on the Mac caught 3 used ads through Afterlib copy matches, so this check is worth keeping.

## Second cloud test: live calls with the keys (2026-11-12, PRD session)

This test made real read-only calls, where the first test only checked that hosts could be reached. It wrote nothing to the sheet and posted nothing in Slack. Python here is 3.13.18.

| Step | Result | Time | Detail |
|---|---|---|---|
| Secrets present | PASS | – | ADTRUFFLE_KEY, CLICKUP_TOKEN, AUTO_PR_URL and AUTO_PR_SECRET: all true. Values were not printed. |
| `python3 catalogue.py` (ClickUp REST) | PASS | 41.8 s | 2,091 tasks (ZA 1,180, CH 911); 2,090 with a SKU; 2,049 with an own link; 7,019 used FB ids and 1,091 Afterlib ids from the spy-link field. |
| AdTruffle `POST /v1/ads/search` (limit 2, Funnelish, active, reach ≥ 20k) | PASS | 0.9 s | 2 ads returned, both sicherheitsblog.safe-pro.co, technology `funnelish`, last seen 2026-11-11. |
| AdTruffle `GET /v1/usage` | PASS | 0.3 s | Pro plan; API today 351 of 2,000 new ads used (1,649 left); month 2,629 of the 20,000 fair use, period ends 2026-12-05. |
| Sheet receiver `action: ping` | PASS | 5.4 s | ok, 28-column header, 47 rows in "Auto PR" (batch 1 + batch 2). |
| Sheet receiver `action: used_ads` | PASS | 78.5 s | 18,044 FB ids, 3,950 Afterlib ids (1,457 with a store domain). Tracker 6,929 FB / 1,711 Afterlib; Creative research B&H 4,104 / 1,477; Prod research B&H 13,586 / 1,826 links from 3,906 Mary Ann rows. 78 s is well under the 6-minute web-app limit, but it is slower than the 43 s on the Mac. |
| `python3 -m pip install playwright` | PASS | 8.6 s | Playwright 1.65.1. |
| `python3 -m playwright install --with-deps chromium` | PASS | 31.7 s | Headless Chromium downloaded. |
| Afterlib share link, headless | FAIL (expected) | 22 s until timeout | HTTP 403 and a Cloudflare "Just a moment..." page; no `[data-collation-id]`. This matches the first test. Afterlib is handled by the Mac-built cache file (see above), so this is not a blocker. |
| safe-pro order page price, headless | PASS | 7.5 s | 2x €35.99, 4x €44.99, 6x €59.99; the cheapest offer is €35.99 for 2 pieces. The page also shows strike-through prices (€79.99, €119.97) and small add-ons (€4.95, €7.99), so the price reader must pick the cheapest *offer*, not the lowest number on the page. |

Total time of the steps: about 3.3 minutes, plus about 40 s for the Playwright install at the start of every run.
