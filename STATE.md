# PRAUTO: current state

_Last updated: 2026-11-23. This file on `main` is the current record. Read it and `README.md` at the start of every session. Update it at the end of every session and every working day, then commit, push and merge into `main` (rules in `README.md` and `CLAUDE.md`)._

Two automations live here (see `README.md`): **flow A, "Product Research"** in `product_research/` and **flow B, "Funnelish Competitors"** in `competitor_list/`. (23 Nov: the owner renamed flow A; "Auto PR" is now only the name of its sheet tab.)

---

## 1. Done

### Flow A: Product Research
- Memo (Checkpoint 1) and PRD written (`product_research/docs/`). PRD status: **Draft, waiting for the owner's approval**.
- Owner's rule list agreed point by point, last update 16–17 Nov (`docs/owner_feedback_rules.md`).
- Working code: `catalogue.py` (ClickUp, ~2,091 tasks), `sweep.py` (AdTruffle), `gethookd_sweep.py` (GetHookd), `meta_search.py` (Meta Ad Library API with usage pacing), `keys.py`.
- Sheet receiver `auto_pr_receiver.gs` **version 10** is live (23 Nov: `find_shops` added) (actions: ping, append, rows, update, set_ads, set_fields, setup, used_ads, inspect, tabs, …).
- Test run 1 (12 Nov, 47 rows) kept in tab "Auto PR (test 1)" with feedback. Run 2026-11-13-a and later fixes delivered.
- "Auto PR" tab: **18 rows** (ping, 20 Nov).
- All cloud dependencies proven (PRD §11), except Afterlib (blocked in the cloud on purpose).

### Flow B: Funnelish Competitors
- Own spreadsheet with its own Apps Script receiver `comp_receiver.gs` **version 2** (ping, read_tab, comp_setup, comp_add_cols, comp_dropdown, comp_write, comp_delete; grows the tab when full).
- Tab has **1,907 shop rows**, 16 columns (ping, 20 Nov).
- Done rounds: AdTruffle collection (`competitors_at.py`), evidence builder, bulk fill (Adheart + Meta + funnel visit), recheck (18 Nov), round 2 (+ resume, r2b, r2c), round 3, round 4, Proven competitor column, Main niches from ad texts.
- Chain runner `run_chain.sh`: follows "Other stores" one round per run (owner's go needed for each round), restartable from the sheet (rc rounds).
- Junk filter (`junk.py`): throwaway/redirect/tracker domains and clickbank.net stay out. 20 Nov: the owner removed 151 random-looking rows + clickbank.net (none had owner notes; only 2 were active, owner: not relevant). They are in `not_listed.jsonl`. teethcaredirect.com was removed by mistake and put back (row 1907).
- 23 Nov: owner's rules written into `CLAUDE.md`.
- 23 Nov: "Found in" without copying tabs: new receiver step `find_shops` (version 10, live) and `competitor_list/found_in.py`. Live check of the tab names in "Found in": Adheart 1,900, Prod research B&H 369, Tracker: Creative Source Tracker 349, Proven Competitors 95, and smaller tabs. Owner published version 10 the same day. Test: the new way (`find_shops`) and the old copy gave exactly the same tabs for all 268 shops tested (150 random + 118 where the column and the copy differ); 0 missed. About 3 s per shop. The old copy took about 24 min after the owner deleted the empty rows of "Prod research B&H" (now 3,999 rows). `find_shops` is the main way from now on. With the owner's OK, the missing research tabs were added to "Found in" of 116 rows (only added; 105 "Prod research B&H", 12 "Meta_ad_keywords_V2", 9 "Tracker: Creative Source Tracker"). 3 rows (10 getnuvie.com, 350 purepawlabs.com, 577 funnelish.com) keep "Meta_ad_keywords_V2" although that tab no longer mentions them (nothing is removed). The tabs "Auto PR (test 1)" and the old "Funnelish Competitors" backup no longer exist in the Product & Creative Research spreadsheet.
- **"Found in" is filled** for 1,905 of the 1,907 rows (checked 20 Nov). The two empty ones are elverrashop.com and calira-shop.com, which the owner added by hand on 18 Nov without a full check. A recheck never removes items from "Found in". It only adds new ones. In a new session, a newly found shop gets "Adheart" only, not the research-tab names, because the copies of the research tabs (`data/competitors/sheets/`) are gone. `dump_sheets.py` (20 Nov) makes them again but is far too slow: "Prod research B&H" (~52,000 rows) copies at ~2,000 rows per 6–7 min, so 3+ hours, and Google cut the connection. It is not run automatically.
- `rx.py` receiver helper now in the repo (no longer in a scratch folder). Rechecks no longer repeat items in list columns.
- 20 Nov: repo split into `product_research/` and `competitor_list/`.
- 20 Nov: **the competitor list no longer depends on an old session's files.** `sheet_state.py` rebuilds what the rounds need from the sheet and the repo: shops already listed and their other stores (sheet), proven competitors (seed CSV + "Proven competitor" column + other stores, several links deep; matches the sheet's 1,272 proven rows exactly), and shops checked but left out (`competitor_list/not_listed.jsonl`, committed, filled by `bulk_competitors.py`). `round2.py`, `round3.py`, `fill_proven.py`, `make_proven_other.py`, `bulk_competitors.py` and `run_chain.sh` use it. Tested with reads only.

## 2. Running

- **Nothing is running in this container** (checked 20 Nov: no processes, no `data/` folder).
- `data/` is not committed and lives only in the container that made it. The last chain run (`run_chain.sh`, rc rounds) ran in an earlier session; its progress files (`data/competitors/rc*_state*.json`) are gone with that container. **The owner stopped the chain on 20 Nov** (they only wanted the round of the 516 shops' other stores; that round, round 4, finished). `run_chain.sh` can now start in a new session as it is: a dry run of round 1 from the sheet finds **1,098 other stores not yet in the tab** (814 of them other stores of proven shops). Some were probably checked and rejected before, but that record was lost with the old container, so they are checked once more.
- No scheduled routine exists yet (planned, PRD W11). No Slack messages are sent.

## 3. Secrets and keys (names only, never values)

| Name | Kind | Used by |
|---|---|---|
| `ADTRUFFLE_KEY` | env variable (cloud) / macOS keychain | `product_research/sweep.py`, `competitor_list/competitors_at.py` |
| `CLICKUP_TOKEN` | env variable / keychain | `product_research/catalogue.py` |
| `AUTO_PR_URL` | env variable / keychain | Product Research receiver web app address |
| `AUTO_PR_SECRET` | env variable / keychain; also the **script property** `AUTO_PR_SECRET` in both Apps Script projects | both receivers |
| `COMP_URL` | env variable / keychain | competitor list receiver web app address (`rx.py`) |
| GetHookd token | network secret of the cloud environment (proxy adds it for `app.gethookd.ai`); optional env override `GETHOOKD_TOKEN` | `gethookd_sweep.py` |
| Meta Ad Library token | network secret (proxy adds it for `graph.facebook.com`, saved 17 Nov); optional env override `META_TOKEN` | `meta_search.py`, `resolve_ads.py` |
| Adheart API key | network secret (proxy adds the `apikey` header for `api.adheart.me`) | `competitor_list/adheart.py` |

Connectors used by sessions: AdTruffle, ClickUp, Slack, Google Drive, Shopify (plus Gmail, Calendar available).

## 4. Open tasks

- [ ] **Owner decides** whether to also rename the "Auto PR" sheet tab, `auto_pr_receiver.gs` and the `AUTO_PR_URL` / `AUTO_PR_SECRET` secrets to the new name "Product Research" (one step together: tab, new script version, secrets in the cloud and on the Mac, code).

### Flow A: Product Research (PRD §12 work items)
- [ ] Owner approves the PRD and `judge_instructions.md` (W6, not written yet).
- [ ] W1 Afterlib backfill on the owner's Mac → `docs/afterlib_cache.json` + how-to.
- [ ] W2 `used_ads.py` (used-ad record from receiver, catalogue, Afterlib cache, "Auto PR" tab rows).
- [ ] W3 tests per rule in `tests/`.
- [ ] W4 `rules.py`; `sweep.py` survives a failing store and stops at its budget.
- [ ] W5 `pages.py` (Funnelish markers, order page, prices).
- [ ] W7 `run.py` (gather / deliver / report, dry run by default).
- [ ] W9 add the 25 extra ads to 13 batch-1 rows (file is on the Mac; needs owner's OK).
- [ ] W10 owner approves the Slack note text.
- [ ] W11 `routine_prompt.md` and the scheduled routine (owner confirms schedule).
- [ ] W12 end-to-end dry run in the cloud, then first delivered run with owner's OK.
- [ ] W13 README update; fold `docs/prd_working_notes.md` into the PRD and remove it (owner's call).
- [ ] Reach the run target (at least 8, max 10–12 rows per run in the test phase).

### Flow B: Funnelish Competitors
- [ ] **Waits for the owner's go:** next round of `run_chain.sh` ("Found in" now works in a new session through `find_shops`) (one round per go; 1,098 other stores not checked yet), then commit and push `competitor_list/not_listed.jsonl`.
- [ ] Keep rechecking status / activity of the 1,907 shops on a schedule (no schedule yet).
- [ ] Remove the one-off scripts once no longer needed (`fix_recheck.py`, old `run_r2*.sh` / `resume_round2.sh`), owner's call.

## 5. Issues pending / to solve

- **Pool too small (PRD pre-mortem 1):** fresh, rule-passing Funnelish ads run out fast; most candidates fail on sizes, price, pills or products we already run. GetHookd and the Meta API widened the pool; still to prove over several runs (V31).
- **Afterlib blocks the cloud:** used-ad check relies on Meta ad ids until the Mac cache exists (V10, V11). Ads from shops with unresolved Afterlib links get a warning.
- **ClickUp "launched" status is unreliable:** such matches are added as relaunch with a warning until we can read the ad accounts.
- **AdTruffle data defects:** age filter, reach sort and "live" flag are wrong; price unusable. Everything is re-checked locally (V13, V14).
- **Mary Ann's tab is huge:** some sheet operations are slow; a call right after a write can wait ~5 min. Resends are safe (Row key).
- **Receiver publishing is manual:** every `.gs` change needs the owner to deploy a new version.
- **`data/` is lost with each container.** Competitor list: solved on 20 Nov (sheet + `not_listed.jsonl`), as long as `not_listed.jsonl` is committed after every run. Still in `data/` only: round 2's saved ClickUp/AdTruffle/GetHookd sources (round 2 leaves a missing source out). Product research: run folders and caches (`data/<run>/`, `meta_cache.jsonl`, `catalogue.json`) are rebuilt by running the scripts again.
- Open PRD assumptions not yet proven: V16 full sweep in the cloud, V26 Slack posting from a routine, V27 Row key format across runs, V28 routine runs without approval prompts.
- Out of scope for v1: catching a competitor re-uploading an ad we used under a new ad id.
