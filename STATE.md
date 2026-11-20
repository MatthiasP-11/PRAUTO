# PRAUTO: current state

_Last updated: 2026-11-20. Update this file at the end of every session: what changed, what is running, what is still open._

Two automations live here (see `README.md`): **product research ("Auto PR")** in `product_research/` and the **competitor list ("Funnelish Competitors")** in `competitor_list/`.

---

## 1. Done

### Product research ("Auto PR")
- Memo (Checkpoint 1) and PRD written (`product_research/docs/`). PRD status: **Draft, waiting for the owner's approval**.
- Owner's rule list agreed point by point, last update 16–17 Nov (`docs/owner_feedback_rules.md`).
- Working code: `catalogue.py` (ClickUp, ~2,091 tasks), `sweep.py` (AdTruffle), `gethookd_sweep.py` (GetHookd), `meta_search.py` (Meta Ad Library API with usage pacing), `keys.py`.
- Sheet receiver `auto_pr_receiver.gs` **version 9** is live (actions: ping, append, rows, update, set_ads, set_fields, setup, used_ads, inspect, tabs, …).
- Test run 1 (12 Nov, 47 rows) kept in tab "Auto PR (test 1)" with feedback. Run 2026-11-13-a and later fixes delivered.
- "Auto PR" tab: **18 rows** (ping, 20 Nov).
- All cloud dependencies proven (PRD §11), except Afterlib (blocked in the cloud on purpose).

### Competitor list ("Funnelish Competitors")
- Own spreadsheet with its own Apps Script receiver `comp_receiver.gs` **version 2** (ping, read_tab, comp_setup, comp_add_cols, comp_dropdown, comp_write, comp_delete; grows the tab when full).
- Tab has **1,907 shop rows**, 16 columns (ping, 20 Nov).
- Done rounds: AdTruffle collection (`competitors_at.py`), evidence builder, bulk fill (Adheart + Meta + funnel visit), recheck (18 Nov), round 2 (+ resume, r2b, r2c), round 3, round 4, Proven competitor column, Main niches from ad texts.
- Chain runner `run_chain.sh` (follow "Other stores" until a round finds none), restartable from the sheet (rc rounds).
- Junk filter (`junk.py`): throwaway/redirect/tracker domains and clickbank.net stay out.
- `rx.py` receiver helper now in the repo (no longer in a scratch folder). Rechecks no longer repeat items in list columns.
- 20 Nov: repo split into `product_research/` and `competitor_list/`.

## 2. Running

- **Nothing is running in this container** (checked 20 Nov: no processes, no `data/` folder).
- `data/` is not committed and lives only in the container that made it. The last chain run (`run_chain.sh`, rc rounds) ran in an earlier session; its progress files (`data/competitors/rc*_state*.json`) are gone with that container. **Whether the chain finished is not confirmed.** To continue: rebuild `rc0_shops.json` from the sheet and start `run_chain.sh` again.
- No scheduled routine exists yet (planned, PRD W11). No Slack messages are sent.

## 3. Secrets and keys (names only, never values)

| Name | Kind | Used by |
|---|---|---|
| `ADTRUFFLE_KEY` | env variable (cloud) / macOS keychain | `product_research/sweep.py`, `competitor_list/competitors_at.py` |
| `CLICKUP_TOKEN` | env variable / keychain | `product_research/catalogue.py` |
| `AUTO_PR_URL` | env variable / keychain | Auto PR receiver web app address |
| `AUTO_PR_SECRET` | env variable / keychain; also the **script property** `AUTO_PR_SECRET` in both Apps Script projects | both receivers |
| `COMP_URL` | env variable / keychain | competitor list receiver web app address (`rx.py`) |
| GetHookd token | network secret of the cloud environment (proxy adds it for `app.gethookd.ai`); optional env override `GETHOOKD_TOKEN` | `gethookd_sweep.py` |
| Meta Ad Library token | network secret (proxy adds it for `graph.facebook.com`, saved 17 Nov); optional env override `META_TOKEN` | `meta_search.py`, `resolve_ads.py` |
| Adheart API key | network secret (proxy adds the `apikey` header for `api.adheart.me`) | `competitor_list/adheart.py` |

Connectors used by sessions: AdTruffle, ClickUp, Slack, Google Drive, Shopify (plus Gmail, Calendar available).

## 4. Open tasks

### Product research (PRD §12 work items)
- [ ] Owner approves the PRD and `judge_instructions.md` (W6, not written yet).
- [ ] W1 Afterlib backfill on the owner's Mac → `docs/afterlib_cache.json` + how-to.
- [ ] W2 `used_ads.py` (used-ad record from receiver, catalogue, Afterlib cache, Auto PR rows).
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

### Competitor list
- [ ] Confirm the chain run finished (a round that found no new shops); restart it if not.
- [ ] Keep rechecking status / activity of the 1,907 shops on a schedule (no schedule yet).
- [ ] Remove the one-off scripts once no longer needed (`fix_recheck.py`, old `run_r2*.sh` / `resume_round2.sh`), owner's call.

## 5. Issues pending / to solve

- **Pool too small (PRD pre-mortem 1):** fresh, rule-passing Funnelish ads run out fast; most candidates fail on sizes, price, pills or products we already run. GetHookd and the Meta API widened the pool; still to prove over several runs (V31).
- **Afterlib blocks the cloud:** used-ad check relies on Meta ad ids until the Mac cache exists (V10, V11). Ads from shops with unresolved Afterlib links get a warning.
- **ClickUp "launched" status is unreliable:** such matches are added as relaunch with a warning until we can read the ad accounts.
- **AdTruffle data defects:** age filter, reach sort and "live" flag are wrong; price unusable. Everything is re-checked locally (V13, V14).
- **Mary Ann's tab is huge:** some sheet operations are slow; a call right after a write can wait ~5 min. Resends are safe (Row key).
- **Receiver publishing is manual:** every `.gs` change needs the owner to deploy a new version.
- **`data/` is lost with each container:** long runs need restartable state (the chain already is) or a durable place for run data.
- **Docs out of date:** `product_research/README.md` says the receiver is version 6 (live is 9); the header comment in `auto_pr_receiver.gs` says version 2.
- Open PRD assumptions not yet proven: V16 full sweep in the cloud, V26 Slack posting from a routine, V27 Row key format across runs, V28 routine runs without approval prompts.
- Out of scope for v1: catching a competitor re-uploading an ad we used under a new ad id.
