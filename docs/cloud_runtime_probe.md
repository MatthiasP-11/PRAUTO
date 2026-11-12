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
