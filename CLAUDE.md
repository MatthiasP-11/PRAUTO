# PRAUTO: instructions for Claude sessions

PRAUTO is the repo and project name. It holds two automations: **flow A, "Product Research"** (`product_research/`) and **flow B, "Funnelish Competitors"** (`competitor_list/`), plus **flow C, "Ad Library Research"** (`ad_library_research/`), approved 23 Nov and being built (plan: `ad_library_research/PLAN.md`). Never call flow A "Auto PR" (too close to PRAUTO); only the sheet tab, `auto_pr_receiver.gs` and the `AUTO_PR_` secrets still carry that name until they are renamed together. `README.md` explains both; each folder has its own README.

## Rules for every session

- **`main` is the single source of truth.** Work on `main`, or merge your branch into `main` before ending the session. This file (`CLAUDE.md`) on `main` is the current record: the rules first, then the "Current state" part at the end.
- **At the start of every session, read this file and `README.md` first.** Ignore notes, files or plans from an older workspace (scratch folders, an old `data/` folder, an earlier chat's memory): cloud workspaces expire, and anything not committed here is gone.
- **At the end of every session, and at the end of every working day, update the "Current state" part of this file** (done, running, secret names, open tasks, issues), **then commit and push it**, and merge it into `main`.
- **Secrets are never written to the repo**, not even in this file: names only, never values (see `product_research/README.md`, "Secrets").
- Run every command from the repo root (the shared `data/` folder is there and is not committed).
- Competitor list: after a run, commit and push `competitor_list/not_listed.jsonl`, or the next session checks those shops again.

## Working with the owner

- The owner is **Matthias The Great**. Refer to them as they/them.
- Write to the owner in **plain, short, full sentences without jargon**. Give numbers and row numbers, not code.
- **Show before you change:** before deleting rows or changing many rows at once, show the owner the exact list and wait for their OK. A "done" or "go" for one step is not an OK for the next one.
- **Flow C test rows (owner, 24 Nov):** don't list new test rows in the chat for approval; write them straight into the "Ad Library Research" tab (and their log lines) and tell the owner the sheet rows. The owner checks them in the sheet. This covers only adding new result rows and log lines; changing or deleting existing rows still needs the owner's OK.
- **Ads 2–6 (owner, 25 Nov):** first the same competitor's other ads for the same product, highest reach first; each at least 14,000 reach and at least 650 reach per day it ran. Only when the competitor doesn't have enough, fillers from other competitors with the same or a very similar product: at least 20,000 reach and at least 1,000 per day. A row that can't reach 5 such ads is dropped.
  From now on, new rows follow this rule. A row with fewer than 5 good ads can no longer be written to the sheet. (PLAN.md rules 8–12)
- **No duplicate creatives (owner, 25 Nov):** the 6 ads of a row must all be different creatives. Ads whose picture or video is the same (also when uploaded again under another ad ID) count as one; only the one with the highest reach stays. (PLAN.md rule 13)
  **Videos (owner, 25 Nov):** video ads are not removed as duplicates automatically (the same cover or hook can hide a different variation). The owner checks videos and rejects duplicates by hand. The automatic duplicate check applies to image ads only.
- **Branded competitors (owner, 26 Nov):** Branded competitors whose video ads are hard to edit (for example the German health magazines and Morge): only take their German-language ads, so the videos can be copied as they are. (PLAN.md rule 41)
- **2a. German first (owner, 27 Nov):** searches in German-language markets (DE, AT, CH) come before searches in English-language markets (GB, IE). (PLAN.md rule 2a)
- **5b. Highest reach first (owner, 27 Nov):** the rows of a run are ordered by Ad 1's reach. Row 1 is the product with the highest-reach Ad 1 found, row 2 the second highest, and so on. (PLAN.md rule 5b)
- **Drops (owner, 27 Nov):** pills, capsules, drops and supplements in at most 10% of rows (drops count in the 10%). No syrups, food or e-books. (PLAN.md rule 19)
- **Rule 20: breast enlargement products are OK (owner, 27 Nov).** (PLAN.md rule 20)
- **Rules of 27 Nov (owner approved):** Variants: products with more than 2 variant options (sizes, colours, models) are out (PLAN.md rule 17). Price: the price of one piece is read from the product's own order page (rule 16). Season: judged by the launch date (the search date plus about 3 weeks), not the search date. So summer and garden products are out from about 10 November (rule 23). Too branded: brands that sell through their own brand shop are out (rule 21a). Already tested with the same ads: a relaunch is out when its ads are the ones we already used in CH (same picture or video, also in another language) (rule 34a). Relaunch or new: A new advertorial with a different angle, or a different product with a similar name, is a new funnel (rule 33).
- **New rules (owner, 27 Nov):** rules meant to prevent repeated mistakes are proposed to the owner first and added only after their OK.
- **Flow D (owner, 27 Nov):** approved rows of "Ad Library Research" go to the "Prod research_OFFIC_CH" tab of "New Product Research" by the rules in `quotation/PLAN.md`.
- **CH only (owner, 27 Nov):** All rows are for CH. A relaunch only when we already tested the product in CH; otherwise "New funnel". (PLAN.md rule 32)
- **"Continue without my confirmation" covers only the step the owner named**, never the rounds or steps after it. Ask again before each new round.
- When the owner names a list of shops, count them back (duplicates included) and say if something doesn't match.
- **"Save this":** before saving, tell the owner exactly what will be saved (the text or change) and in which files, and ask if that is OK. Save only after the owner confirms, and save it exactly as confirmed.
- Never send Slack messages and never create a schedule until the owner decides. Don't open pull requests unless the owner asks.
- Don't get around bot checks or blocks (Cloudflare, the web archive blocks the cloud): report them instead.
- When the cloud computer restarts or is wiped, say so plainly, say what was lost, and carry on from the sheet and the repo.

## Competitor list rules (owner's decisions)

**Never lose information.**
- Never write in, and never delete a row with something in, the **"Owner notes"** column.
- Never remove or overwrite important information: shop domains, Facebook page names and IDs, top product names, other stores, "Found in". A recheck only **adds** new items to these columns.
- A recheck may update Status, Active / not active, Checked on, Funnel hosts and the proof link (only when the new value isn't empty). When something changed, add one sentence to the end of Notes ("Rechecked DATE: status changed from … to … (why)"); never rewrite Notes.

**Funnelish proof** (applies to every row, old and new):
- *Funnelish confirmed*: at least 5 "funnelish" markers on a page of the shop, **or** DNS shows the shop (or its www) points to Funnelish (a CNAME containing "funnelish").
- *Not Funnelish*: no proof, and an own page loads as Shopify, Heyflow or another real page (at least 3,000 bytes, not Cloudflare, not parked or for sale).
- *Can't check* (pages don't load): "Probably Funnelish" when at least 30% of the ad links look like funnel links, otherwise "Probably not Funnelish".
- These 10 shops are **Funnelish confirmed by the owner and are never rechecked**: lavira-shop.com, kylariblog.com, zelevoria.com, veltana.com, miselorablog.com, zelinablog.com, amaliablog.com, lorantia.com, elverrashop.com, calira-shop.com.

**Active** means ads are running right now (Meta Ad Library, or the links a Facebook page runs now) **and** the funnel page loads (not Cloudflare, not parked).

**Proven competitor** (column with "Proven competitor" / "Not proven competitor"):
- Proven: the owner's proven lists, the winning funnels in `product_research/docs/winning_funnels_seed.csv`, shops the owner names as winners (for example the OG winners qartel.co, lioralife.com, aromaevasion.com, bewegungsmeister.de, alluria.de, vitanorr.com, karlundlina.de), and **the other stores of proven shops, several links deep** (the owner approved this chain rule).
- Not proven: shops that come only from AdTruffle, GetHookd or ClickUp.

**Which shops go in the tab:**
- Funnelish confirmed or Probably Funnelish, or any proven competitor.
- Left out: shops that aren't proven and aren't Funnelish, and shops with no ads at all. Record them in `competitor_list/not_listed.jsonl`.
- **Random-looking addresses stay out** (throwaway ad, redirect and tracking domains like fm6zf7ar1nm.com), unless Funnelish is confirmed on them (`junk.py`). The owner removed 151 of them plus clickbank.net on 20 Nov and wants them out. Real brands with numbers in the name stay (care4vitality.com is a real competitor, im8health.com). Show the owner the list before removing any more.

**Main niches:** read from the ad texts (`niche.py`), format "Skin care (anti-aging, eye bags), Joints & pain (knees)". Never use Adheart's verticals ("nutra", "ecomm", "novel").

**Rounds:**
- Order used for new sources: other stores of proven shops, then ClickUp, then AdTruffle, then GetHookd.
- "Following other stores" (the other stores of the newest shops) is **one round per owner's go**. `run_chain.sh` stops after one round by default.
- Write each shop to the sheet as soon as it is checked, so a stopped run loses nothing. After a run, give the owner a short summary: shops added, Funnelish and Active counts, proven vs not proven, what was skipped and why.

**Sheet scripts:** the competitor list writes only through `comp_receiver.gs` (the "Funnelish Competitors" spreadsheet, `COMP_URL`). Product Research uses `auto_pr_receiver.gs` (Product & Creative Research spreadsheet, `AUTO_PR_URL`). The competitor list only reads from that spreadsheet, through the `find_shops` step of `auto_pr_receiver.gs`, to fill "Found in" (`competitor_list/found_in.py`). The old "Funnelish Competitors" backup tab in the Product & Creative Research spreadsheet no longer exists. Any `.gs` change needs the owner to publish a new version; give them short steps.

## Git

- Commit and push to `main`. Never put model names or identifiers in commits, code or docs.

---

## Current state

_Last updated: 2026-11-27 (flow B chain round 1 finished on the owner's Mac, 263 more big stores removed with the owner's OK, tab 2,149 rows; runs C-2026-11-25-2/3/4: rows 27–30 written, no 5th row; run C-2026-11-25-1 written: rows 33–40; Main niches proposal finished, 455 rows, waiting for the owner). Update this part at the end of every session and every working day (see "Rules for every session")._

### 1. Done

#### Flow A: Product Research
- Memo (Checkpoint 1) and PRD written (`product_research/docs/`). PRD status: **Draft, waiting for the owner's approval**.
- Owner's rule list agreed point by point, last update 16–17 Nov (`docs/owner_feedback_rules.md`).
- Working code: `catalogue.py` (ClickUp, ~2,091 tasks), `sweep.py` (AdTruffle), `gethookd_sweep.py` (GetHookd), `meta_search.py` (Meta Ad Library API with usage pacing), `keys.py`.
- Sheet receiver `auto_pr_receiver.gs` **code version 10** is live, published as Apps Script deployment **Version 12** on 23 Nov 13:14 (two separate counters: the code's own number, and Google's count of publishes) (23 Nov: `find_shops` added) (actions: ping, append, rows, update, set_ads, set_fields, setup, used_ads, inspect, tabs, …).
- Test run 1 (12 Nov, 47 rows), run 2026-11-13-a and later fixes delivered.
- "Auto PR" tab: **18 rows** (ping, 20 Nov).
- All cloud dependencies proven (PRD §11), except Afterlib (blocked in the cloud on purpose).

#### Flow C: research from the competitor list ("Ad Library Research"), being built
- 23 Nov: plan written with the owner, `ad_library_research/PLAN.md`: Meta Ad Library first, Adheart when needed, based on the competitor list; tiers A/B/C/D (A = Funnelish confirmed + proven + active), rechecks after 7/7/14/30 days, test run stops at 10 rows, activity log with run IDs, results tab next to "Funnelish Competitors", rule changes (1, 3, 21, 22 dropped except Ad 1 on Funnelish; 10, 27, 30 changed). Open questions answered 23 Nov (plan section 9). **Plan approved by the owner on 23 Nov.** Build progress is tracked in `ad_library_research/README.md`.
- 23 Nov, build step 1: `comp_receiver.gs` **version 3, published by the owner on 23 Nov**. New steps: `alr_setup` (tabs "Ad Library Research" with the "Auto PR" columns plus Tier, and "Activity log"), `alr_rows`, `alr_append`, `alr_set_ads`, `alr_set_fields`, `log_append`, `comp_set_col` (one column for many shops in one write), `comp_new_colour` (light yellow for rows whose "Added on" is in the last 7 days). `comp_write` never changes a filled "Added on". Tested on a fake sheet.
- 23 Nov, build step 2 (code only): `competitor_list/tier.py` (tier rule), `fill_added_tier.py` (dry run by default). Dry run on the live tab: 1,907 "Added on" to fill from "Checked on" (627 × 18 Nov, 1,040 × 19 Nov, 240 × 20 Nov); tiers A 153, B 233, C 189, D 1,332 (same as the plan). `bulk_competitors.py` sets "Added on" and Tier for new shops and Tier on rechecks; `run_chain.sh` runs `fill_added_tier.py --write` after `fill_proven.py`. **Written 23 Nov with the owner's go:** tabs "Ad Library Research" and "Activity log" created (empty) right of "Funnelish Competitors"; columns "Added on" (C, after "Checked on") and "Tier" (G, after "Proven competitor") added and filled for all 1,907 rows (checked by reading back: every "Added on" equals "Checked on", every Tier matches the rule); light yellow for rows added in the last 7 days. The tab now has 18 columns.
- 23 Nov: `meta_search.py` now includes GB and adds UK reach from Meta's per-country breakdown (checked on 242 ads: no double counting).

#### Flow B: Funnelish Competitors
- Own spreadsheet with its own Apps Script receiver `comp_receiver.gs` **version 4 live** (24 Nov) (ping, read_tab, comp_setup, comp_add_cols, comp_dropdown, comp_write, comp_delete; grows the tab when full).
- Tab has **2,149 shop rows** (27 Nov, after round 1 and the removal of 321 + 263 big stores), 18 columns (23 Nov: "Added on" and "Tier" added).
- Done rounds: AdTruffle collection (`competitors_at.py`), evidence builder, bulk fill (Adheart + Meta + funnel visit), recheck (18 Nov), round 2 (+ resume, r2b, r2c), round 3, round 4, Proven competitor column, Main niches from ad texts.
- Chain runner `run_chain.sh`: follows "Other stores" one round per run (owner's go needed for each round), restartable from the sheet (rc rounds).
- Junk filter (`junk.py`): throwaway/redirect/tracker domains and clickbank.net stay out. 20 Nov: the owner removed 151 random-looking rows + clickbank.net (none had owner notes; only 2 were active, owner: not relevant). They are in `not_listed.jsonl`. teethcaredirect.com was removed by mistake and put back (row 1907).
- 23 Nov: owner's rules written into `CLAUDE.md`.
- 23 Nov: "Found in" without copying tabs: new receiver step `find_shops` (live) and `competitor_list/found_in.py`. Live check of the tab names in "Found in": Adheart 1,900, Prod research B&H 369, Tracker: Creative Source Tracker 349, Proven Competitors 95, and smaller tabs. Owner published the new version the same day. Test: the new way (`find_shops`) and the old copy gave exactly the same tabs for all 268 shops tested (150 random + 118 where the column and the copy differ); 0 missed. About 3 s per shop. The old copy took about 24 min after the owner deleted the empty rows of "Prod research B&H" (now 3,999 rows). `find_shops` is the main way from now on. With the owner's OK, the missing research tabs were added to "Found in" of 116 rows (only added; 105 "Prod research B&H", 12 "Meta_ad_keywords_V2", 9 "Tracker: Creative Source Tracker"). 3 rows (10 getnuvie.com, 350 purepawlabs.com, 577 funnelish.com) keep "Meta_ad_keywords_V2" although that tab no longer mentions them (nothing is removed). The tabs "Auto PR (test 1)" and the old "Funnelish Competitors" backup no longer exist in the Product & Creative Research spreadsheet.
- **"Found in" is filled** for 1,905 of the 1,907 rows (checked 20 Nov). The two empty ones are elverrashop.com and calira-shop.com, which the owner added by hand on 18 Nov without a full check. A recheck never removes items from "Found in". It only adds new ones.
- `rx.py` receiver helper now in the repo (no longer in a scratch folder). Rechecks no longer repeat items in list columns.
- 20 Nov: repo split into `product_research/` and `competitor_list/`.
- 20 Nov: **the competitor list no longer depends on an old session's files.** `sheet_state.py` rebuilds what the rounds need from the sheet and the repo: shops already listed and their other stores (sheet), proven competitors (seed CSV + "Proven competitor" column + other stores, several links deep; matches the sheet's 1,272 proven rows exactly), and shops checked but left out (`competitor_list/not_listed.jsonl`, committed, filled by `bulk_competitors.py`). `round2.py`, `round3.py`, `fill_proven.py`, `make_proven_other.py`, `bulk_competitors.py` and `run_chain.sh` use it. Tested with reads only.

### 2. Running

- `data/` is not committed and lives only in the container that made it. The last chain run (`run_chain.sh`, rc rounds) ran in an earlier session; its progress files (`data/competitors/rc*_state*.json`) are gone with that container. **The owner stopped the chain on 20 Nov** (they only wanted the round of the 516 shops' other stores; that round, round 4, finished). `run_chain.sh` can now start in a new session as it is: a dry run of round 1 from the sheet finds **1,098 other stores not yet in the tab** (814 of them other stores of proven shops). Some were probably checked and rejected before, but that record was lost with the old container, so they are checked once more.
- No scheduled routine exists yet (planned, PRD W11). No Slack messages are sent.

### 3. Secrets and keys (names only, never values)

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

### 4. Open tasks

- [ ] **Owner decides** whether to also rename the "Auto PR" sheet tab, `auto_pr_receiver.gs` and the `AUTO_PR_URL` / `AUTO_PR_SECRET` secrets to the new name "Product Research" (one step together: tab, new script version, secrets in the cloud and on the Mac, code).

#### Flow A: Product Research (PRD §12 work items)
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

#### Flow C
- [x] Owner approved `ad_library_research/PLAN.md` (23 Nov).
- [x] Owner published `comp_receiver.gs` version 3; tabs created; "Added on" and "Tier" filled (23 Nov).
- [x] Build step 3, page picker `ad_library_research/pick_pages.py` (23 Nov, reads only; owner's decisions in PLAN.md section 5, step 2).
- [x] Build step 4, ad puller `ad_library_research/pull_ads.py` (23 Nov; test on 6 tier A shops, see the folder README).
- [x] Owner decided 23 Nov: ads taken down by Meta may be Ad 1, through Adheart (PLAN.md rules 7 and 27).
- [x] Build step 5, ad checker `ad_library_research/check_ads.py` (23 Nov). Real landing links always from Adheart by Meta ad ID, never the display link (owner).
- [ ] Owner gives an example Adheart ad link (web address format for the row's Ad link).
- [x] Build step 6, funnel checker `ad_library_research/check_funnels.py` (23 Nov).
- [x] Owner's line 23 Nov (PLAN.md rule 20): sex toys and erection aids not OK for now; intimacy health and potency supplements OK.
- [x] Adheart ad link for the rows: `https://adheart.me/en/ads/s_<Meta ad ID>` (owner tested 23 Nov).
- [x] Build steps 7–8 (23 Nov): `build_candidates.py`, `write_rows.py`; used-ad record (18,325 + 50 Auto PR + 7,187 ClickUp Meta ad IDs) in `data/ad_library/used_ads.json`, ClickUp catalogue rebuilt (2,133 tasks).
- [x] **Test run C-2026-11-23-1 written 23 Nov with the owner's go:** 10 rows in "Ad Library Research" (sheet rows 2–11) and 137 lines in "Activity log" (next checks of these pages due 30 Nov, empty pages 23 Dec). Reach was first sent divided by 1,000 (showed "0k"); fixed the same evening with `alr_set_ads` (full numbers; the tab shows them as "225k").
- [x] 24 Nov, owner's feedback on the layout and contents: Kind/SKU fixed by the owner's rules (FuelSync first Relaunch CHP959, then New funnel CH by the owner's word; VisionPro = Relaunch ZA BHP582 + new CH, Velodent = Relaunch CHP261, the rest New funnel CH), Competitor price = 1-piece price in local currency and EUR, OptiWatt's real order page /ow/sp. Written to the 10 rows with `alr_set_fields`.
- [x] 24 Nov: owner published `comp_receiver.gs` **version 4**; `alr_layout` copied the old "Auto PR" tab's look onto "Ad Library Research" (all 39 columns; blue headers, Ad 1–6 green/blue/pink/orange/red/purple, no text wrapping except Competitor price, row height 90, first row and 2 columns frozen; Tier styled like "Proven competitor"); `alr_setup` re-run (Kind drop-down: Relaunch / New funnel). Old layout saved in `data/ad_library/old_layout.json`.
- [x] 24 Nov, rule 27 corrected by the owner (two screenshots): **Meta link for every ad that still shows in the Meta Ad Library, active or inactive; Adheart link only when Meta shows "later disabled for not following our Advertising Standards" or "Ad isn't in the Ad Library".** The earlier change ("Meta link only for running ads", row 10) was a misunderstanding and is undone in `PLAN.md`, `check_ads.py` and `verify_links.py` (opens every Meta link slowly; a page it can't check keeps its Meta link with "link not checked" in the Match note). Check of the 60 ads in the 10 rows: 56 taken down by Meta (Meta's data; 3 spot-checked in the browser), 2 not in the Ad Library (row 4 ads 3 and 4), 2 still show as Inactive: **row 2 Ad 3 (3042907836040116) and row 4 Ad 5 (1499252584991413) changed back to their Meta links with the owner's OK** (read back; reach of rows 2 and 4 rewritten as full numbers, unchanged in the sheet).
- [x] **Run C-2026-11-25-1 (owner asked 25 Nov for 8 rows, written straight away): rows 33–40** (FlexiSoin Relaunch CH CHP518 + ZA BHP607, Astelle, Urovital, Amalise, Korean age-reverse cream (skincu.com), Orelvia, Cevoria, IntimCure); Activity log +248 lines (32 more tier A shops; the pull stopped at shop 33 on Meta's "reduce the amount of data" error, fixed: smaller pages, then page by page, refused pages logged as not checked). 7 rows from the 30-day window, IntimCure from 60 days (every other 30-day product broke a rule). Left out: erection aids and arousal gels (rule 20), RadarShield speed-camera detector (illegal in CH), Longlash mascara (only 4 ads, no fillers: rule 11a), ManPulse (prostate massager = sex toy), skincu body oil (CHP672 ready for launch), Affinera (CHP803 launched), tanning drops (season question open), products already in the tab. Fixed order-page finder re-run on run C-2026-11-24-1: 284 of 374 order pages found (was 232).
- [x] 25 Nov, owner's new rule for ads 2–6: same competitor first, highest reach first, at least 14,000 reach and 650 a day; fillers from other competitors at least 20,000 reach and 1,000 a day; a row that can't reach 5 such ads is dropped (`build_candidates.py`, `write_rows.py` refuses rows under 5 ads). Owner: check rows 2–40 and fix the sheet without asking. Done: ads of 13 rows replaced (4, 5, 10, 13, 14, 15, 23, 24, 25, 26, 37, 38, 40; 29 new Meta links not checkable: Facebook held the cloud back, kept as Meta links). 14 rows can't reach 5 ads: 9 deleted 25 Nov (GuardCam, TravelNet, Repelix, AuriClear, ClearRoot, Nexiva, SoundEase, Amalise, Cevoria) after the owner published `comp_receiver.gs` **version 5** (new `alr_delete`, never deletes a row with Approved ticked or Feedback); the tab now has 27 rows (2–28; the owner also deleted VisionPro on 25 Nov); 5 have the owner's Approved/Feedback: rows 6 Lunavio and 8 Velisse deleted by the owner by hand (25 Nov); rows 7 Visuron, 9 Orthevia and 11 Uricorex **kept as they are** (owner, 25 Nov: approved, although under 5 good ads). Rule text saved in PLAN.md and CLAUDE.md with the owner's OK.
- [x] 25 Nov (owner): new column **"Ad 1: started on"** (after "Ad 1: active since"), `comp_receiver.gs` **version 6** published by the owner; filled for all 27 rows (read back: no other cell changed); `write_rows.py` fills it for new rows. The owner also deleted VisionPro; the tab has 27 rows (2–28).
- [x] 25 Nov, owner's feedback in the tab: duplicate creatives (rule 13 saved with the owner's OK), Ad 1 of OxyVera taken down (Adheart link now), VenomBelle fillers were body products for a face funnel, Evendra price (£19.95, fixed), Orelvia ad 2 a different product, IntimCure's stronger ad on ukwellnessblog.com (now Ad 1; it stopped 21 Aug, outside the 90-day window: owner asked). New `ad_library_research/creatives.py`: picture fingerprints (Adheart preview, else a screenshot from the Meta page; Facebook's placeholder pictures never count) and `dedupe`; `build_candidates.py` uses it. With the owner's OK: duplicates removed in every row (approved rows kept even under 5 ads: Visuron, Orthevia, Uricorex now 2 ads each), fillers checked by eye (Astelle + elycurabiotech gums, IntimCure + sernalique LuxeSens). VenomBelle and Evendra deleted by the owner by hand; the tab has 25 rows (2–26). Ads without a picture are kept, flagged in Match note and with light grey cells (`comp_receiver.gs` **version 7**, `alr_flag`, published 25 Nov): JointEase ads 3 and 5, VitaLegs ad 5, FlexiSoin ad 3. IntimCure keeps the 71k ad as Ad 1 (owner, 25 Nov: "it's fine").
- [x] **Runs C-2026-11-25-2/3/4 (owner asked 25 Nov for 5 more rows): 4 rows written, rows 27–30** (Nagelpilz-Lösung + Gel gesundheits-redaktion.de, Relaunch CHP565 ClearToe, 'launched' in ClickUp: written with a warning, owner to say whether it runs; Anti-Fußpilz-Gel + Spray; Morge Tallow Balm morgeskin.com, Relaunch CHP105, all 6 ads grey (no picture); Dermo Relief cream marien-apotheken.de, 90-day window). No 5th row: the rest of tier A was capsules or powder (supplement cap, rule 19), over €65, too few ads or already in the tab. Tier B (run -4, 50 shops) was almost all big stores and marketplaces (Amazon, dm, bipa, Cartier, Dior, criteo, country endings like co.id) that came in as 'other stores'; only nex-breath.com and luftrein.com were real, neither passed. Activity log now 2,725 lines. `check_ads.py --adheart-only` skips opening public Meta pages (otherwise a big run is stuck for hours). **Ask the owner:** tier B holds marketplaces and big brands; should they be left out of flow C (and maybe the competitor list)?
- [x] **26 Nov (owner asked for 11 more CH rows, then "5 rows, as new and as high reach as possible"):** 321 big stores / non-competitors removed from the competitor list (backup `competitor_list/removed_big_stores_2026-11-26.jsonl`, now in `not_listed.jsonl` and `ad_library_research/not_competitors.txt`, skipped by `pick_pages.py`); rule 41 saved (branded competitors: German ads only). Runs C-2026-11-26-1 (39 tier C shops) and -2 (30 shops), logs written; -3 (40 tier C shops) started. Rows 27–30 (Torkéra, Venora, NovaCare, RoamiFi) and **rows 33–37** (Myko nail fungus solution Relaunch CHP565 'launched' warning, Veloren veneers Relaunch CHP261, VeinCalm, SnoreFree wristband Relaunch CHP409 with CHP430 'launched' warning, Vespera tartar foam). Owner feedback fixed: row 27 Relaunch CHP073; row 28 ads 4–5 removed (other shops' "Venora" are different products, now 3 ads). Rows 31–32 are empty. **Owner's rule changes 26 Nov, not yet saved to PLAN.md (ask "save this" first):** drops are not supplements; "already in the tab in a similar form" no longer rules a product out; ads 2–6 = the competitor's top ads for that product by reach, no minimum (fillers only when the competitor has fewer than 5, and they must be the same-looking product); Ad 1 = strongest ad of the last 90 days, newer preferred. `check_ads.py --adheart-only` and 6 Adheart workers added.
- [x] **27 Nov: rows 36–52 written** (17 rows from runs C-2026-11-26-3, C-2026-11-27-1, C-2026-11-27-2; ordered by Ad 1 reach, rule 5b): new funnels Tibetan bracelet, Bandou, ArthroCare+ (the one free supplement place), ReNerv 3D, Virelle, Thermio, ClearLenz; relaunches RelivaNeck CHP550, InFlair CHP219, VaxBorta CHP954, RootBurn CHP658, Silkora CHP536, Solyra CHP062, DinaBase CHP440, Dentiva CHP890, VenomGlow CHP1128, Neurivane CHP519 ('launched' ones with a warning). Held back: SafePro X (1.6M reach; CHP389 'ready for launch'), NailPure/Nailvera (CHP422), PuurSkin (CHP625). Out: neck pillow (€99), BreastBoost and Firmora (capsules). Owner 27 Nov: always write rows straight to the sheet; relaunches found along the way go in too; tiers B and C switched (sheet updated, 315 cells); breast enlargement OK (rule 20 saved); German shops first; new code: `product_image.py` (picture checked by eye before writing), ClickUp CH check in `build_candidates.py`, `run_batches.sh` (10 shops at a time, running).
- [ ] Order-page finder: `check_funnels.py` now clicks only visible order buttons (hidden copies made it miss about 20 funnels on 24 Nov; the owner checked them: the pages are fine). Re-run on the missed funnels in the next run.
- [x] 24 Nov: `verify_links.py` safeguard: when Facebook holds the cloud back it answers "Ad isn't in the Ad Library" even for running ads (first check: 25 of 25); a running ad with that answer, or a check where most answers say so, counts as "not checked" (keeps its Meta link). Second check the same day: 25 of 25 shown.
- [x] 24 Nov (owner): rule 23 (season) follows the date of the search: only summer products in winter (Dec–Feb) and winter products in summer (Jun–Aug) are out; spring and autumn everything is fine; 3 weeks lead (summer products back from ~8 Feb, winter products from ~10 Aug); ZA the other way round (`owner_feedback_rules.md` and `PLAN.md`).
- [x] **Run C-2026-11-24-1 (owner asked 24 Nov for 20 more rows of recent winners): 20 rows written 24 Nov (sheet rows 12–31; Activity log now 1,059 lines); + row 32 Oravelle (mullein detox pen, top winner on 6 shops of one competitor; Relaunch CH CHP1005 HerbaPuff, copied from sovarello.com/orvlede; owner: a product on many shops is a top winner); its ad links follow the corrected rule 27 (checked 24 Nov: 95 of 120 ads taken down by Meta → Adheart; the other 25 opened and shown → Meta)** (`write_rows.py --run-id C-2026-11-24-1 --write`; 922 log lines for 60 more tier A shops). 11 rows from the 30-day window, 4 from 60 days, 5 from 90 days. EcoPower = Relaunch CHP994 and GuardCam = Relaunch CHP1160 (both 'launched' in ClickUp: written with a warning (rule 34); asked the owner whether they run, then held back if yes). Pictures of EcoPower and Repelix to be checked by the owner. Sweet-spot analysis (24 Nov): see the chat summary in ad_library_research/README.md.
- [ ] **Owner reviews the 10 rows** (Approved tick box, Feedback). Next run only after their go. Data in `data/ad_library/C-2026-11-23-1/` (lost if the computer is wiped: rebuild with pull_ads → check_ads --fillers → check_funnels → build_candidates). For the test run the judged step (step 7) is done by Claude in the session, like flow A's test run 1.
- [ ] Ask the owner: 12 rows have Adheart's "ecomm, nutra, novel" in "Main niches" (against the rule) and 381 rows have it empty; Owner said 23 Nov: let it run. `competitor_list/refill_niches.py` works out a proposal for **455 rows** (empty or with Adheart words) into the work file `data/competitors/niche_proposal.json` (after every shop); `push_niches.sh` copies it to `competitor_list/niche_proposal.json` and commits and pushes it every 20 minutes, so the repo copy only changes then (finished 25 Nov: all 455 done), writes nothing. About 1 shop per minute (~7–8 hours). Show the owner the list, then `--write` only after their OK. **If the run stopped** (restart, wiped computer, new session): `nohup python3 -u competitor_list/refill_niches.py >> data/competitors/niche_proposal.log 2>&1 &` and `nohup competitor_list/push_niches.sh > data/competitors/push_niches.log 2>&1 &`; shops already in the proposal (work file, or the repo copy in a new session) are skipped. Tell the owner what was lost (at most 20 minutes).
- [ ] **Ask the owner** when the first pages are still empty after their 90-day check (no ads in 30 + 90 days): should such pages be skipped from then on? Not before. The Python package `playwright` is missing in a fresh cloud session (needed by steps 5–6 and by `competitor_list/meta_status.py`); Chromium itself is at `/opt/pw-browsers/chromium`.

#### Flow B: Funnelish Competitors
- [x] **Round 1 of `run_chain.sh` finished 27 Nov ~01:30 on the owner's Mac** (owner's go 24 Nov; moved from the cloud, which kept switching off). 1,096 other stores checked (820 proven). 806 added to the tab, of which 154 were among the 321 removed 26 Nov; 301 left out (185 not Funnelish, 56 probably not, 57 random-looking, 3 no ads; in `not_listed.jsonl`). Of the 652 still in the tab after 26 Nov: Funnelish confirmed 57 (19 active), Probably Funnelish 162, Not Funnelish 374, Probably not 59; active 142; proven 616, not proven 36; tier A 14, B 123, C 5, D 510. Then `fill_proven.py` + `fill_added_tier.py --write` over all rows (7 rows changed). **27 Nov, with the owner's OK: 263 more big stores / non-competitors from this round removed** (list `competitor_list/big_stores_proposal_round1.md`, copy of the rows `competitor_list/removed_big_stores_2026-11-27.jsonl`, added to `not_listed.jsonl`); 0 had owner notes, none Funnelish confirmed. Tab: **2,149 shop rows**. Two workers stopped the first night (Product & Creative Research sheet answered `find_shops` too slowly; about 12 hours lost); restarted with `data/competitors/rc1_retry.sh` (restarts a worker until its part is done). Mac setup: Python 3.9, `playwright` 1.60.0 with its own Chromium; keychain `ADHEART_KEY` (a second Adheart key made 25 Nov for the Mac, DefaultApplication; the cloud keeps its own) and `COMP_URL`; start with `nohup caffeinate -i competitor_list/run_chain.sh >> data/competitors/run_chain.log 2>&1 &`, Mac plugged in, lid open. Open: the run doesn't filter big stores itself (the owner's 26 Nov rule is only applied by hand afterwards).
- [ ] After this round: next round of `run_chain.sh`, again only with the owner's go ("Found in" now works in a new session through `find_shops`) (one round per go; the other stores of round 1's new shops), then commit and push `competitor_list/not_listed.jsonl`.
- [ ] Keep rechecking status / activity of the 1,907 shops on a schedule (no schedule yet).
- [ ] Remove the one-off scripts once no longer needed (`fix_recheck.py`, old `run_r2*.sh` / `resume_round2.sh`), owner's call.

### 5. Issues pending / to solve

- **Pool too small (PRD pre-mortem 1):** fresh, rule-passing Funnelish ads run out fast; most candidates fail on sizes, price, pills or products we already run. GetHookd and the Meta API widened the pool; still to prove over several runs (V31).
- **Afterlib blocks the cloud:** used-ad check relies on Meta ad ids until the Mac cache exists (V10, V11). Ads from shops with unresolved Afterlib links get a warning.
- 23 Nov (owner): of the "launched" matches in test run C-2026-11-23-1 only **BHP959 FuelMax (ZA) is really active**; 24 Nov: owner withdrew the CHP994 remark and said BHP959, CHP959 and CHP994 are **not** the same product or funnel as rows 2–3 (FuelSync changed to New funnel CH, although CHP959/BHP959 cards list lavira-shop.com/fue/adv as competitor link; owner informed); CHP994 PowerSaver, BHP582 ClearVision, BHP1438 GuardCam and CH FuelSaver are not. Ask the owner which matches are active until the ad accounts can be read.
- **ClickUp "launched" status is unreliable:** such matches are added as relaunch with a warning until we can read the ad accounts.
- **AdTruffle data defects:** age filter, reach sort and "live" flag are wrong; price unusable. Everything is re-checked locally (V13, V14).
- **Mary Ann's tab is huge:** some sheet operations are slow; a call right after a write can wait ~5 min. Resends are safe (Row key).
- Old spreadsheet (Product & Creative Research) ID is in the `url` of `auto_pr_receiver.gs` ping (not a secret).
- **Receiver publishing is manual:** every `.gs` change needs the owner to deploy a new version.
- **`data/` is lost with each container.** Competitor list: solved on 20 Nov (sheet + `not_listed.jsonl`), as long as `not_listed.jsonl` is committed after every run. Still in `data/` only: round 2's saved ClickUp/AdTruffle/GetHookd sources (round 2 leaves a missing source out). Product research: run folders and caches (`data/<run>/`, `meta_cache.jsonl`, `catalogue.json`) are rebuilt by running the scripts again.
- Open PRD assumptions not yet proven: V16 full sweep in the cloud, V26 Slack posting from a routine, V27 Row key format across runs, V28 routine runs without approval prompts.
- Out of scope for v1: catching a competitor re-uploading an ad we used under a new ad id.
