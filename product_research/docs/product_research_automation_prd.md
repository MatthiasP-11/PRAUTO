# Product research automation: PRD

**Constraint:** Every new and relaunch funnel depends on finding strong competitor ads by hand, and that work takes three people today: Mary Ann searches, Matthias The Great approves each product, and Diane checks each row a second time.
**Memo:** [`docs/memo.md`](memo.md) (Checkpoint 1, 2026-11-12). Live evidence: [`docs/prd_working_notes.md`](prd_working_notes.md) and [`docs/cloud_runtime_probe.md`](cloud_runtime_probe.md).
**Initiative:** standalone
**Kind:** tool
**Date:** 2026-11-12
**Status:** Draft (waiting for Matthias The Great's approval)

---

## Update 2026-11-13 (after the owner's feedback on test 1)

> **In plain words:** The owner reviewed the 47 test rows. His feedback is now a written rule list that every run follows, the sheet has the layout he asked for, and a lean second run delivered 4 improved rows. The biggest lesson is that the pool of fresh, rule-passing Funnelish ads in AdTruffle is already nearly used up after two batches.

- **Rules:** [`docs/owner_feedback_rules.md`](owner_feedback_rules.md) is part of the judged step. It adds these rules: at least 5 ads per row, all different creatives, all live in the Ad Library, and aimed at the same gender as the product; no quiz pages, Shopify order pages or too-branded funnels; at most 5% pills; no sex products, food, syrups or e-books; a strict relaunch rule; never the same product twice; at most 10–12 rows per run in the test phase.
- **Sheet layout (receiver version 5, published by the owner):** the old 47 rows are kept in "Auto PR (test 1)". The new "Auto PR" tab has a green tick box, dropdowns (Kind, Market, Category, Proven competitor, Original country), Mary Ann's "Products image link" + "Image", ADV/LIS link before PP link, and 6 ad slots with "active since" (days) and "reach" each. The totals columns are gone. New actions: `setup` (also moves columns into the agreed order and never repaints the owner's header colours), `rows` (reads the owner's ticks and feedback), `update`, `set_ads` (rewrites a row's ads in order), `inspect`. Ads are ordered by total reach, best first.
- **Run 2026-11-13-a:** 5 rows (SnapSmile, OralEase, PetBiotic, RadarShield, SnoreFree), all of them owner-requested fixes of test-1 rows, with 5–6 live ads each. Where a product had too few live ads of its own, the row was filled with live ads from competitors selling the same product (owner's rule). About 650 AdTruffle ads used. Two new checks proved their worth: looking at the creatives caught a translated duplicate, and the live-only rule dropped two products (Tibetan bracelet, snoring wristband).
- **Pre-mortem 1 has happened:** after removing used ads, test-1 products and the owner's exclusions, only about 36 product groups were left, most with sizes or colours, Shopify order pages, or fewer than 5 live ads. Reaching 10–12 rows per run needs a bigger source (the Meta Ad Library API after the owner's identity step, Afterlib via the Mac, or stores not tagged Funnelish), which is a decision for the owner.
- **Receiver behaviour found:** Mary Ann's tab is too big for some sheet operations. Reading its colour rules froze the script for about 10 minutes, so that step was removed. Calls straight after a write can also wait up to 5 minutes. `run.py` must allow for that wait and retry, and never resend a write blindly; Row key dedupe makes a resend safe anyway.

## 1. Beginning State

> **In plain words:** Today a person does all of the product research by hand, and nothing runs on its own. In one long working day (2026-11-12) we proved, step by step, that a computer can do each part of the job, and we delivered 47 research rows that way. This section lists what exists now and what we learned about each system we depend on.

**How the work is done today.** Mary Ann searches Adheart, Afterlib, AdTruffle and the Meta Ad Library for competitor ads that reached many people in a short time. She checks by eye whether we already used an ad, by comparing it with three sheet tabs (Creative Source Tracker, Creative research B&H and Prod research B&H). Matthias The Great approves or rejects every product, and Diane checks every row a second time. Since September 2025 about 3,600 products went through this, and only about 60% were approved.

**What exists in this repository (commit `b6752bd` and later).**

| File | What it does now |
|---|---|
| `catalogue.py` | Reads all ZA and CH funnel tasks from ClickUp through its REST API and writes `data/catalogue.json`: SKU, product name, funnel type, our own links, competitor links and the ad ids we already used. In the cloud it read 2,091 tasks in 42 s. |
| `sweep.py` | Searches AdTruffle's Funnelish ads under the rules, slicing by niche and reach band to get past the 200-result limit, and opens every passing ad in full. A full sweep saw 951 ads, of which 443 passed, in 7.5 minutes on the Mac. |
| `auto_pr_receiver.gs` | A Google Apps Script web app inside the Product & Creative Research sheet. It answers `ping`, appends rows to the "Auto PR" tab (skipping a row whose Row key already exists), and returns the used-ad record from the three tabs (`action: used_ads`). It cannot change a row it wrote earlier. |
| `keys.py` | Reads a secret from the environment (cloud) or the macOS keychain (Mac). |
| `docs/winning_funnels_seed.csv` | The 100 funnels with more than €1k profit and their 76 competitor domains (the proven competitors). |

**What was delivered by hand today.** 47 rows in "Auto PR": batch 1 in rows 2–19 (10 relaunch, 8 new) and batch 2 in rows 20–48 (18 relaunch, 11 new). One message was posted in #product-research. Batch 2 rejected 33 used ads (3 of them caught only by an Afterlib copy match), 7 products with sizes or colours, 7 over €60, 1 page without Funnelish and 1 dead page. It also found 25 extra ads for 13 batch-1 rows, which could not be added because the receiver can only append.

**What each system does, as observed live.**
- **AdTruffle** (REST API with `ADTRUFFLE_KEY`, plus the claude.ai connector). It is the only ad source for v1. It filters by Funnelish on the landing page, countries, reach and age. Its own filters are not fully reliable: the age filter lets in ads 4–9 days old, the reach sort sorts by the reach of all copies, the "live" flag is wrong in both directions, and its price field is empty or not a one-piece price. So every rule is checked again locally, and the price is read from the competitor's order page. The plan is Pro: 2,000 new ads a day through the API, 20,000 a month fair use (shared with the team's own app use, about 285 a day), with the month resetting on the 5th.
- **ClickUp** (REST API with `CLICKUP_TOKEN`). Our catalogue: ZA Space (1,180 tasks) and CH Space (911 tasks). Reading through the connector costs 6–8k tokens per task, which is why the REST API is used.
- **The sheet** (through the receiver at `AUTO_PR_URL`, secret `AUTO_PR_SECRET`). The used-ad record took 78.5 s in the cloud: 18,044 Meta ad ids and 3,950 Afterlib ids, 1,457 of them with a store domain. Prod research B&H counts only its top 4,000 rows and only Mary Ann's rows. Every change to the script needs the owner to publish a new version by hand.
- **Afterlib.** A share link, opened in a real browser, shows Meta's collation id, page id, domain and the ad text. It is **blocked from the cloud on purpose** (HTTP 403, a Cloudflare challenge), and it works on the owner's Mac. So Afterlib links are resolved on the Mac into a cache file, and the cloud run only reads that file.
- **Competitor pages.** Funnelish pages carry `img.funnelish.com` and `funnelish.session` in their code; 28 of 28 candidate domains in batch 1 did. Some sites refuse plain downloads (403 or 429) but open in a headless browser. The safe-pro order page was read headless in the cloud: 2x €35.99, 4x €44.99, 6x €59.99.
- **Slack.** #product-research is channel C09ENLDKMNU (private). The connector can read and post it.
- **Shopify** (connector). It is connected to the ZA store only. A product's name can be found from its SKU by searching `product_type:<SKU>`.
- **Cloud runtime.** Two cloud tests passed (see `docs/cloud_runtime_probe.md`). The four secrets are present, Playwright with Chromium installs in about 40 s, and the AdTruffle, ClickUp and Slack connectors work inside a cloud routine.

## 2. Desired State

> **In plain words:** Twice a week, without anyone searching, a list of competitor products appears in the "Auto PR" tab, and a short message in Slack says it is there. Every row has already been checked against the owner's rules, so the owner only has to tick yes or no. Mary Ann no longer searches and Diane no longer re-checks.

- A cloud routine runs on this repository on Monday and Thursday mornings (Lisbon time), and more often in the first two weeks.
- Each run adds new rows to "Auto PR". Each row is one product with 2 to 6 of its best ads, and it is marked as a **relaunch** (the same or a similar product as one of our ZA or CH funnels) or a **new funnel** (for CH only). When the match is uncertain, the row says "possible relaunch".
- Every row has passed every rule: Funnelish landing page; ads shown in FR, BE, NL, GB, IE, DE, DK, SE, FI, AT or CH (an ad shown only in CH or NO cannot pass, because no reach is published for it); each ad at least 8 days old, at least 20,000 reach, at least 1,000 reach per day and seen in the last 7 days; the cheapest offer on the order page at most €60 (or the same in CHF or GBP); and the buyer does not have to choose a size or a colour.
- No ad in a row has been used before: none of its Meta ad ids is in the used-ad record, and its text does not match a used Afterlib ad from the same store.
- When a later run finds more ads for a product it already delivered, it adds them to that earlier row (empty Ad slots only) instead of making a new row. The owner's tick and feedback are never touched.
- After each run, one message in #product-research says how many rows were added, of which kind, and links to the tab. A failed run also says so in Slack.
- Success, as the memo defines it, over four weeks (eight runs): at least 12 new and 12 relaunch rows approved per run, at least 80% of rows approved, no approved row uses a used ad, no searching by Mary Ann and no second check by Diane.

## 3. Chosen Path

> **In plain words:** We let a cloud Claude session do the work on a schedule, because some steps need judgement (is this the same product as ours? what is the cheapest price on this page?), and a plain script cannot make those judgements. Everything that can be a fixed rule is written as code with tests; Claude makes only the judgement calls, following a written instruction file. Afterlib, which refuses the cloud, is handled by a file prepared on the owner's Mac.

**Chosen:** a scheduled cloud Claude routine on the PRAUTO repository, in the Default cloud environment (four secrets as environment variables, network access Full), with only the connectors it needs: AdTruffle, ClickUp, Slack, Google Drive and Shopify. Each run starts a fresh session that:
1. runs fixed code (`run.py gather`): the ClickUp catalogue, the used-ad record, the AdTruffle sweep, the rule checks, the used-ad matching and the page downloads;
2. does the judged step by following `judge_instructions.md`: group ads into products, check Afterlib copy matches, confirm the Funnelish page, read the cheapest price, apply the variants rule, match relaunches, and pick 2–6 ads, writing `rows.json`;
3. runs fixed code again (`run.py deliver`): it validates `rows.json`, sends the rows to the receiver, and prints the Slack note, which Claude posts through the Slack connector.

**Why not the alternatives.**
- *GitHub Actions with plain scripts:* this cannot make the judgement calls (relaunch match, price reading, variants), which are the steps that decide whether a row is approved.
- *A scheduled task on the owner's Mac:* it was proved to work, but the owner decided on 2026-11-12 that runs happen in the cloud, so they do not depend on the Mac being on.
- *Meta Ad Library API:* blocked until the owner completes Meta's identity confirmation, and the website is not a sanctioned route. It is parked for later, to be added if runs fall short of 12 + 12.
- *Afterlib in the cloud:* refused with a 403 on purpose. Replaced by the Mac-built cache (see §8).

**Where this differs from the memo, by the owner's later decisions.** The memo's country list included NO, plus IT, ES and PT for competitors without cash on delivery. The owner's rules of 2026-11-12 use FR BE NL GB IE DE DK SE FI AT CH, exclude ads shown only in CH or NO, and do not include IT, ES or PT in v1. The memo also named Adheart and the Meta Ad Library; v1 uses AdTruffle only.

## 4. System Narrative

> **In plain words:** This is one run told as a story, from the moment the clock starts it to the moment the Slack message is posted. Every run follows the same steps in the same order, and it stops safely if a step fails.

1. **The schedule fires** (for example Monday 07:41 Lisbon). A fresh cloud session opens on the PRAUTO repository with the routine prompt (`routine_prompt.md`). It installs Playwright and Chromium (about 40 s).
2. **Gather (`python3 run.py gather --run-id 2026-11-16-a`).** The script:
   - checks the AdTruffle budget (§9, cost guard) and stops early with a message if the budget is too low;
   - reads the ClickUp catalogue (about 42 s) into `data/catalogue.json`;
   - reads the used-ad record from the receiver (about 80 s) and the rows already in "Auto PR" (`action: rows`), and merges them with the ClickUp spy-link ids and `docs/afterlib_cache.json` into `data/used.json`;
   - runs the sweep (a few minutes) and checks every ad again against the rules (age, reach, reach per day, last seen, countries);
   - throws out every ad whose Meta ad id, or the Meta id of any of its copies, is in the used-ad record or was already delivered in "Auto PR";
   - marks ads whose store and opening text match a used Afterlib ad in the cache as used, and flags ads whose store matches a used Afterlib link that is not yet in the cache;
   - forms first groups by store domain and landing page, and for each group downloads the landing page and follows its button to the order page with headless Chromium, saving the page text and counting the Funnelish markers;
   - writes `data/<run>/candidates.json` and a short summary.
3. **Judge (Claude, following `judge_instructions.md`).** Claude reads `candidates.json` and, for each group:
   - merges groups that are the same product and splits groups that are not;
   - drops a page with no Funnelish marker (and flags one with only 1–2);
   - reads the cheapest offer a buyer can pay on the order page, converts CHF or GBP to euros, and drops the product if even that offer is above €60;
   - drops the product if the buyer must choose a size or a colour (a choice of pack size is fine);
   - compares the product with our catalogue (competitor links first, then the name, then our own live page) and decides relaunch, possible relaunch, or new; new products are kept for CH only;
   - checks whether the product was already delivered in an earlier run; if so, its new ads become an *update* to that row;
   - picks the 2–6 best ads (highest reach per day, different creatives, all passing every rule);
   - writes `rows.json` (new rows), `updates.json` (extra ads for earlier rows) and `rejections.json` (each dropped product with its reason).
4. **Deliver (`python3 run.py deliver --run-id …`).** The script checks every row (all 28 columns named, a Row key, 2–6 ads, a valid kind and market, a price at most €60, no used ad), sends new rows to the receiver, then sends updates, and writes `data/<run>/report.json`. It prints the Slack note text.
5. **Notify.** Claude posts the note in #product-research through the Slack connector.
6. **If something fails,** the run stops at that step, writes nothing more to the sheet, and posts a short failure note in Slack naming the step. A rerun with the same run id is safe, because rows with an existing Row key are skipped and updates only fill empty slots.

## 5. Domain Model

> **In plain words:** These are the "things" the system works with, and what it knows about each one. Knowing exactly what each thing is keeps the code and the judgement steps from mixing them up.

| Thing | What it is | Key facts it holds | Where it comes from |
|---|---|---|---|
| **Our funnel** | One parent task in ZA Space or CH Space. | task id, market (ZA/CH), SKU (BHP…/CHP…), product name, funnel type (ADV/LIS/PP), status, our own links, competitor links, used ad ids. | `catalogue.py` → `data/catalogue.json` |
| **Candidate ad** | One ad from AdTruffle. | AdTruffle id, Meta ad id (from `ad_library_url`), ids of its copies, page, landing URL and domain, store domain, copy text, reach (EU+UK), started on, last seen on, countries, niche, product type. | `sweep.py` |
| **Used-ad record** | Every ad we used or already delivered. | set of Meta ad ids; Afterlib entries {afterlib id, collation id, page id, domain, opening copy}; ads already in "Auto PR". | receiver `used_ads` and `rows`, ClickUp, `docs/afterlib_cache.json` |
| **Product** | One competitor product, made of one or more candidate ads. | store domain, landing and order page, Funnelish marker count, cheapest offer and currency, variant verdict, relaunch match, the chosen ads. | gather, then the judged step |
| **Relaunch match** | The link between a product and one of our funnels. | matched SKU(s) and market(s), how it matched (competitor URL, name, page content), certainty (sure / possible). | judged step |
| **Row** | One line in "Auto PR". | the 28 columns in the receiver's header, including the Row key, Approved and Feedback. | `rows.json` → receiver |
| **Update** | Extra ads for a row written in an earlier run. | Row key, new ad links, their sources. | `updates.json` → receiver |
| **Run** | One scheduled execution. | run id, start and end time, budget used, counts per step, rejections by reason, errors. | `data/<run>/report.json` |

**Row key.** The key that stops the same product from being written twice. It must stay the same across runs for the same product. The build keeps the format used for batches 1 and 2 (it reads it from the tab through `action: rows`), so that today's 47 rows are recognised. This is open item V27 in §11.

## 6. State & Entity Lifecycles

> **In plain words:** Each thing moves through a few clear stages, and at each stage it either moves on or is dropped with a reason. Because every drop has a reason, every run can say exactly why it rejected what it rejected.

**Candidate ad:** seen → *fails a rule* (age < 8 days / reach < 20k / reach per day < 1k / not seen in 7 days / no start date) **or** passes → *used* (Meta id or copy id in the record / Afterlib copy match / already delivered) **or** fresh → grouped into a product → *picked* for a row (one of the 2–6) **or** not picked (kept in the report).

**Product:** formed → page checked: *not Funnelish* / *page dead* / Funnelish → price checked: *over €60* / *price not readable* (kept with a flag, never silently passed) / at most €60 → variants checked: *must choose size or colour* / fine → matched: relaunch / possible relaunch / new for CH / *new for ZA only* (dropped, ZA takes relaunches only) → *already delivered* (becomes an update) **or** a new row.

**Row:** appended by the receiver (Approved unticked) → the owner ticks Approved and/or writes Feedback → later runs may fill its empty Ad slots (never its Approved or Feedback cells).

**Run:** scheduled → setup → gather → judge → deliver → notified → done. From any step: failed → failure note in Slack → can be rerun safely with the same run id.

## 7. Value Stream

> **In plain words:** This shows where time goes in one run, compared with today. A run should take well under an hour of machine time and almost none of anyone's time, apart from the owner's yes or no.

| Step | Today (by hand) | Automated run (measured or estimated) |
|---|---|---|
| Setup (Playwright + Chromium) | – | about 40 s (measured in the cloud) |
| Read our catalogue | Mary Ann remembers or searches ClickUp | 42 s (measured in the cloud) |
| Read the used-ad record | eye comparison with three tabs | 79 s (measured in the cloud) |
| Find ads | hours of searching in four tools every day | about 7.5 min for a full sweep (measured on the Mac; not yet run in the cloud) |
| Rules and used-ad check | by eye | seconds (code) |
| Page download, price, variants | by hand per product | about 7–10 s per page (7.5 s measured for one order page); for about 50 products a few minutes with 4 pages at a time |
| Judgement (grouping, relaunch, picking ads) | Mary Ann, then the owner, then Diane | estimated 15–30 min of Claude time per run |
| Deliver and notify | copy into the sheet | about 10 s |
| Owner's approval | approves every product | still approves every row (unchanged, by design) |
| Second check | Diane checks every row twice | none |

## 8. Domain Boundaries

> **In plain words:** This is the list of outside systems, and what the automation is and is not allowed to do with each one. Most of them are read only. The sheet is written only through our own receiver, Slack only gets one message per run, and Afterlib is never touched from the cloud.

| System | Allowed | Not allowed | How |
|---|---|---|---|
| AdTruffle | search and open ads, read usage | saving or hiding ads; going over the budget (§9) | REST API with `ADTRUFFLE_KEY` (the connector is a fallback) |
| ClickUp | read ZA Space and CH Space tasks | any change to tasks | REST API with `CLICKUP_TOKEN` |
| Sheet "Auto PR" | append rows; fill empty Ad slots of earlier rows | changing Approved or Feedback; deleting rows | receiver only (`AUTO_PR_URL`, `AUTO_PR_SECRET`) |
| Sheet tabs Creative Source Tracker, Creative research B&H, Prod research B&H | read through `used_ads` | any change | receiver only |
| Afterlib | nothing from the cloud | any call from the cloud (it is blocked on purpose; its private API is not used anywhere) | the owner's Mac resolves share links in the Claude app's browser into `docs/afterlib_cache.json`, which is committed |
| Competitor pages | open the landing and order page headless, read the text | buying, submitting forms, more than 4 pages at a time, more than 2 at a time on one domain | Playwright Chromium |
| Our own funnel pages | open them to compare content for a relaunch match | any change | Playwright or plain download |
| Slack #product-research (C09ENLDKMNU) | one note per run (or one failure note) | posting anywhere else; posting more than once per run | Slack connector |
| Shopify (ZA store) | look up a product name by SKU when ClickUp has none | any change | Shopify connector |
| Google Drive | read files if the judged step needs a sheet that the receiver does not serve | any change | Google Drive connector |
| Meta Ad Library | links in rows only (`facebook.com/ads/library/?id=…`) | reading it from the cloud (blocked, and not the sanctioned route) | – |

**The Afterlib cache, in detail** (as the owner set out in `docs/cloud_runtime_probe.md`). The file `docs/afterlib_cache.json` holds one entry per Afterlib link: `{afterlib_id, collation_id, page_id, domain, copy_opening}`. The cloud run reads it and never adds to it. A link in the used-ad record that is not in the cache counts as unknown: if a candidate's store matches that link's known domain, the row gets the flag "Afterlib check: N links not resolved", and the owner decides. Until the cache exists, the run matches by Meta ad id only, plus these domain flags for the 1,457 Afterlib links whose store domain is known. New Afterlib links are added on the Mac from time to time, as a small occasional step.

## 9. Proposed Changes

> **In plain words:** These are the files the build session will add or change, and what each will do. Code does the fixed rules, one instruction file guides Claude's judgement, and the sheet receiver gets two new abilities. Nothing is written to the sheet or Slack without a run that the owner has allowed.

**New files**
- `run.py`: the orchestrator. `gather` and `deliver` as in §4, plus `report`. It is safe by default: without `--deliver` it writes nothing to the sheet. It writes everything to `data/<run_id>/` (ignored by git).
- `rules.py`: the rule checks as plain functions (`passes(ad, today)` moves here from `sweep.py`), the country rule (at least one allowed country other than CH alone; NO is not on the list), copy normalisation (lower case, no emojis, no punctuation, single spaces, first 120 characters), used-ad matching (Meta id, ids of copies, Afterlib domain + opening copy, domain-only flag) and the Row key.
- `used_ads.py`: builds `data/used.json` from the receiver (`used_ads`, `rows`), the catalogue and the Afterlib cache.
- `pages.py`: headless Chromium. It opens a landing page, counts `img.funnelish.com` and `funnelish.session`, finds the main button and follows it to the order page, saves the visible text and the list of prices, with a 45 s limit per page and at most 4 pages at a time.
- `judge_instructions.md`: the written rules for the judged step: how to group, how to read the cheapest *offer* (not a strike-through price, shipping or an add-on), currency conversion, the variants rule with examples, the relaunch matching order and when to say "possible relaunch", how to pick 2–6 ads, and the exact format of `rows.json`, `updates.json` and `rejections.json`.
- `routine_prompt.md`: the prompt each scheduled run receives: the steps of §4, the stop rules, and the Slack note format.
- `docs/afterlib_cache.json`: built on the owner's Mac (W1).
- `tests/`: one test file per rule (W3).

**Changed files**
- `sweep.py`: imports the rules from `rules.py`; adds the cost guard; stops when its budget of new ads is used up; survives a failing store or page.
- `auto_pr_receiver.gs`: adds
  - `action: "update"`: `{secret, run_id, updates: [{"Row key": …, "ads": [link…], "sources": "…"}]}`. For each Row key it fills only empty cells among Ad 1–Ad 6, skips links already in the row, adds the sources to "Ad sources", and never touches Approved or Feedback. It answers `{ok, updated, skipped, not_found}`.
  - `action: "rows"`: returns, for every row, the Row key, Kind, Market(s), SKU, Product name, Competitor domain, PP and ADV/LIS links and Ad 1–6, so a run knows what was already delivered.
  - `ping` also returns the tab's link (with its gid) for the Slack note.
  After the code is pasted, the owner publishes it: **Deploy → Manage deployments → pencil → Version: New version → Deploy.** The URL stays the same.
- `README.md`: how to run, test and schedule.

**The cost guard** (in `run.py gather`, before the sweep). AdTruffle counts every ad it shows for the first time.
- The run reads `/v1/usage`. Its budget is the smallest of: 1,500 new ads; the API's remaining new ads today minus 200; and the month's remaining fair use minus a reserve of 300 new ads for each day left in the period (the team's own use in the app, about 285 a day).
- The run never goes past **2,000 new ads per day** (the API limit) or **20,000 per month** (the fair use, shared with the team).
- If the budget is below 150, the run skips the sweep and posts "Product Research run skipped: AdTruffle budget is low (N left today, M left this month)".
- The report records the budget used. A full sweep used about 200 new ads today, because most ads were already opened by the team.

**The Slack note** (to be approved by the owner; W10). After a run with rows:

> Product Research run Monday 16 Nov: 14 new rows in the Auto PR tab: 8 relaunches (5 ZA, 3 CH) and 6 new funnels for CH. 3 rows are marked "possible relaunch" and 1 row has a flag, please look at those first. 9 earlier rows got extra ads. Rejected this run: 21 ads we already used, 4 products with sizes or colours, 3 over €60, 1 page without Funnelish. Open the rows: <link to the Auto PR tab>. Please tick Approved or write feedback in each row.

After a run with no rows: "Product Research run Monday 16 Nov: no new product passed the rules today. Rejected: …" After a failed run: "Product Research run Monday 16 Nov stopped at <step>: <short reason>. Nothing more was written to the sheet. It can be run again safely."

## 10. Impact Map

> **In plain words:** This shows who and what is affected by the change. The biggest change is for the people: Mary Ann stops searching, Diane stops re-checking, and the owner reviews a ready list in one tab.

| Who or what | Before | After |
|---|---|---|
| Mary Ann | searches four tools every day for products | no product searching; her time goes to work the owner chooses (out of scope) |
| Matthias The Great | approves products one by one, many of them weak | ticks yes or no in "Auto PR", on rows that already passed his rules; reads one Slack note per run |
| Diane | checks every row a second time | no second check |
| Sheet "Auto PR" tab | 47 rows from today | new rows each run; earlier rows get extra ads |
| Sheets "Prod research B&H" and the other tabs | written by hand | unchanged; read only |
| ClickUp | source of funnels | unchanged; read only |
| AdTruffle credits | about 285 new ads a day by the team | plus a run's budget (at most 1,500 per run, under the daily and monthly limits) |
| Slack #product-research | messages by the team | plus one note per run |
| Owner's Mac | ran today's batches | only the occasional Afterlib cache step |
| Cloud account | – | one scheduled routine; one session per run |

## 11. Validation Log

> **In plain words:** Every assumption the design rests on was tested live wherever possible. This table lists each test and its result. "Confirmed" means it was seen working; "open" means it is not proven yet and the build or the first runs must prove it.

| # | Assumption | How it was probed | Live result | Status |
|---|---|---|---|---|
| V1 | The four secrets are available in the cloud. | env check, this session | ADTRUFFLE_KEY, CLICKUP_TOKEN, AUTO_PR_URL, AUTO_PR_SECRET all present | Confirmed |
| V2 | The ClickUp catalogue can be read in the cloud cheaply. | `python3 catalogue.py` in the cloud | 2,091 tasks (ZA 1,180, CH 911) in 41.8 s | Confirmed |
| V3 | The AdTruffle REST API works from the cloud. | `POST /v1/ads/search` (limit 2, Funnelish, active, reach ≥ 20k) | 2 Funnelish ads in 0.9 s; usage read in 0.3 s | Confirmed |
| V4 | The sheet receiver answers from the cloud. | `ping` | ok, 28-column header, 47 rows, 5.4 s | Confirmed |
| V5 | The used-ad record can be read in the cloud within the 6-minute web app limit. | `used_ads` | 18,044 FB ids, 3,950 Afterlib ids (1,457 with domain) in 78.5 s | Confirmed |
| V6 | Playwright and Chromium install in the cloud. | `python3 -m pip install playwright` and `python3 -m playwright install --with-deps chromium` | 8.6 s + 31.7 s | Confirmed |
| V7 | The cheapest offer can be read from an order page headless in the cloud. | safe-pro checkout page | 2x €35.99 / 4x €44.99 / 6x €59.99 in 7.5 s; also strike-through prices and add-ons on the page | Confirmed |
| V8 | Afterlib can be read from the cloud. | headless share link, this session and the first cloud test | 403 and a Cloudflare challenge; no collation id | Confirmed blocked; design uses the Mac cache |
| V9 | An Afterlib share link gives Meta's collation id, page id, domain and copy. | Claude app browser on the Mac | collation 1410008421345361 read; collation ids match Meta's | Confirmed (Mac only) |
| V10 | The Afterlib cache file exists. | – | not built yet | Open (W1) |
| V11 | Old numeric Afterlib links (`sharableAd?ad_id=766669318`) can be resolved. | – | not probed | Open (W1 measures it) |
| V12 | AdTruffle's Funnelish tag is right. | page code of 28 candidate domains | 28/28 had Funnelish markers (2 with only 1–2 hits) | Confirmed; the run still re-checks |
| V13 | AdTruffle filters can be trusted as they are. | pool probe of 150 ads | no: age filter lets in 4–9 days, reach sort uses copies' reach, "live" flag wrong both ways | Confirmed defects; rules re-checked locally |
| V14 | AdTruffle's price can be used for the €60 rule. | 15 `get_ad` calls | null on 7, not one-piece on 8 | Confirmed unusable; price read from the page |
| V15 | The 200-result limit can be passed by slicing. | full `sweep.py` on the Mac | 951 ads seen, 443 passing, 82 stores in 7.5 min; about 200 credits | Confirmed on the Mac |
| V16 | The full sweep runs in the cloud in the same time. | – | not run in the cloud (to save credits) | Open (W12 dry run) |
| V17 | UK reach is published. | AdTruffle reach_uk; Meta UK ad | 32/150 ads with UK reach; UK-only ad showed reach 23,550 | Confirmed |
| V18 | Ads shown only in CH or NO have no reach. | Meta ad detail pages | no reach section for CH-only and NO-only ads | Confirmed; such ads are excluded (owner) |
| V19 | Used ads can be matched against AdTruffle. | Meta id via `get_ad` `ad_library_url`; Afterlib domain + copy | batch 1: 15 used by FB id; batch 2: 33 used, 3 by Afterlib copy | Confirmed |
| V20 | A relaunch can be recognised by content, not only by URL. | 3 examples (hebratis, favelins, lunesouri) | exact URL matched 1 of 3; content matched all 3 | Confirmed as a method; accuracy is measured by approvals |
| V21 | Our own pages are live for content comparison. | sample of own links | ZA 16/17 and CH 12/12 return 200; missing pages return a true 404 | Confirmed |
| V22 | `find_similar_ads` gives the same product. | joint cream test | it follows the ingredient, not the product | Confirmed unreliable; every extra ad is judged |
| V23 | The receiver skips a row whose key exists. | resending batch 1 | all 18 skipped | Confirmed |
| V24 | The receiver can add ads to earlier rows. | – | the `update` action does not exist yet | Open (W8; needs the owner to publish a new version) |
| V25 | The AdTruffle, ClickUp and Slack connectors work in a cloud routine. | first cloud test (a routine) | get_usage, filter_tasks (100 tasks), read_channel all worked | Confirmed |
| V26 | A routine can post the Slack note. | – | posting was done from a Mac session only | Open (W12) |
| V27 | The Row key format stays the same across runs, so today's 47 rows are recognised. | – | format of batches 1–2 not read back yet | Open (W8 `rows`, W7) |
| V28 | The routine fires on its cron schedule without asking for tool approvals. | – | a "Run now" start may ask for approvals once | Open (W11) |
| V29 | Shopify can give a product name from a SKU. | `search_products sku:BHP118*` | "BreathEase™", product type BHP118 (ZA store only) | Confirmed for ZA; CH falls back to a flag |
| V30 | A store that errors does not stop the run. | `get_store_ads` on primeprometics.com | MCP parse error on the third ad | Confirmed risk; code must survive it (W4) |
| V31 | The pool is big enough for 12 + 12 approved rows per run. | first day | 47 rows (28 relaunch, 19 new) from the whole feed in one day | Open: the first runs used up the fresh pool; later runs are measured (pre-mortem 1) |

## 12. Work Items

> **In plain words:** This is the build list, in order. Each item says what "done" means, so the build session knows when to move on. Items marked "owner" need a click or a decision from Matthias The Great.

| # | Work item | Done when | Needs |
|---|---|---|---|
| W1 | **Afterlib backfill, one time, on the owner's Mac.** Resolve all 3,950 Afterlib links in the used-ad record (2,493 of them have no domain yet) into `{afterlib_id, collation_id, page_id, domain, copy_opening}` and commit `docs/afterlib_cache.json`. Include a short how-to (`docs/afterlib_backfill.md`) for adding new links later. | the file holds an entry (or a "not found" mark) for every link; timed. About 5 s per link: about 3.5 h one by one, or about 40 min in parallel tabs. | owner's Mac with the Claude app |
| W2 | `used_ads.py`: build `data/used.json` from the receiver, the catalogue, the Afterlib cache and the "Auto PR" rows. | test with a small fixture shows each source counted | W8 for `rows` |
| W3 | **Tests per rule** in `tests/` (`python3 -m unittest`): age (7 days fails, 8 passes, missing start date fails); reach (19,999 fails, 20,000 passes); reach per day (999/day fails, 1,000 passes); last seen (8 days ago fails, 7 passes); countries (CH only fails, NO only fails, CH + DE passes); used-ad match (own Meta id, a copy's Meta id, Afterlib domain + copy, domain-only flag, copy normalisation); dedupe (same product gives the same Row key across runs; an already delivered product becomes an update; the receiver skips an existing key). | all pass | – |
| W4 | `sweep.py`: rules from `rules.py`, survives a failing store, stops at its budget. | test with a fake API | W3 |
| W5 | `pages.py`: Funnelish markers, follow the button to the order page, save text and prices. | the safe-pro page gives €35.99 as one of its offers; a 403/429 site opens headless or is reported | – |
| W6 | `judge_instructions.md`, with worked examples from batches 1 and 2 (price, variants, relaunch, possible relaunch). | the owner has read it (part of the PRD approval) | – |
| W7 | `run.py` (`gather`, `deliver`, `report`), safe by default; validation of `rows.json`. | a dry run writes `candidates.json` and a report and nothing to the sheet | W2–W6 |
| W8 | Receiver: `update`, `rows`, and the tab link in `ping`. **Owner publishes a new version** (Deploy → Manage deployments → pencil → Version: New version → Deploy). | `ping` shows the link; `rows` returns 47 rows; an `update` on a test row fills only empty slots | owner click |
| W9 | Add the 25 extra ads found for 13 batch-1 rows (`extra_ads_for_batch1.json`, on the Mac) through `update`. | 13 rows updated | owner's OK; the file committed from the Mac, or the first run finds the ads again |
| W10 | **Slack note text approved by the owner** (draft in §9). | owner's yes, or his edited text | owner |
| W11 | `routine_prompt.md` and **the routine** (a scheduled task that starts a fresh session each time, on PRAUTO, Default environment, connectors AdTruffle, ClickUp, Slack, Google Drive and Shopify). Proposed schedule: every weekday at 07:41 Lisbon for the first two weeks, then Monday and Thursday at 07:41 Lisbon. | the routine exists; the first fire is started by "Run now" with the owner watching, and the tool approvals are stored | owner confirms schedule |
| W12 | **End-to-end dry run in the cloud** (no sheet or Slack writes), then the first delivered run with the owner's OK. | report reviewed by the owner; first real rows and Slack note posted | W1–W11 |
| W13 | README update; remove `docs/prd_working_notes.md` once its facts are folded in here (owner's call). | README shows run, test and schedule | – |

## 13. Design Rigor Checklist

> **In plain words:** A short list of questions every good design must answer, with where this document answers them. Two answers depend on work that is not done yet, and those are marked.

| Question | Answer |
|---|---|
| Is every rule of the owner written down exactly? | Yes, §2; each has a test (W3). |
| Are fixed rules code and judgement separate? | Yes, §3–§4: code for rules and matching, `judge_instructions.md` for judgement. |
| Is every outside write limited and safe to repeat? | Yes: append with Row key dedupe, update fills empty slots only, one Slack note per run (§8). |
| Can a run be repeated after a failure without harm? | Yes, §4 step 6. |
| Is the cost limited? | Yes, the cost guard in §9 (2,000 a day, 20,000 a month, shared with the team). |
| Are secrets kept out of the repo and the logs? | Yes: environment variables only; code never prints them. |
| Is every dependency proven to work from the cloud? | Yes, except Afterlib (blocked, handled by the cache) and the full sweep and Slack posting from a routine (open, V16, V26). |
| Does every drop have a reason the owner can see? | Yes: `rejections.json` and the Slack note. |
| Is uncertainty shown rather than hidden? | Yes: "possible relaunch", price not readable, Afterlib not resolved, weak Funnelish marker are flags in the row. |
| Is success measurable? | Yes: approvals in "Auto PR" per run against the memo's targets. |
| Are the open assumptions few and owned? | Open: V10, V11, V16, V24, V26, V27, V28, V31, each tied to a work item. |

## 14. Pre-mortem

> **In plain words:** We imagine that, a month from now, the project has failed, and we ask why. These are the three most likely reasons, with what we do now to prevent them.

1. **The list runs dry.** After the first runs, the AdTruffle Funnelish feed (about 800 ads, with a few stores dominating) has few fresh products, so runs deliver far fewer than 12 + 12. *Prevention:* every report counts fresh products and rejections by reason, so a shortfall is visible from the second run. The proven competitors rank first. The parked sources (the Meta Ad Library API after the owner's identity step, and searching beyond Funnelish-only stores) are the planned next step if two runs in a row fall short.
2. **A used ad slips through.** A competitor re-uploads an ad we used under a new id, or an Afterlib link is not in the cache yet, and the owner approves an ad we already used. *Prevention:* matching on Meta ids and the ids of all copies, Afterlib domain + copy from the cache, a flag for unresolved Afterlib links of the same store, and a how-to for adding new Afterlib links on the Mac. Re-uploads under a new id are out of scope for v1, as the memo says.
3. **It fails quietly.** The routine stops at a tool approval prompt, the receiver version was not published, a site starts blocking headless browsers, or AdTruffle changes its API, and no rows arrive while nobody notices. *Prevention:* a failure note in Slack for every stopped run, a "no rows" note when nothing passed, a dry run and a watched first run, and pages that refuse are reported, never counted as passed.

## 15. One-Shot Readiness

> **In plain words:** Can a build session make all of this in one go? Yes, once the owner has approved this document and given the decisions below. Three steps need the owner's hands or the Mac, and the build session is told exactly where to stop and wait for them.

- **Ready now:** the code base (`catalogue.py`, `sweep.py`, `keys.py`, the receiver), the secrets, the cloud network, Playwright, the connectors, the rules, the data formats and the test list. W2–W7 and W11's prompt file can be built and tested without the owner.
- **Needs the owner before or during the build:**
  1. approval of this PRD and of `judge_instructions.md` (W6);
  2. approval of the Slack note text (W10);
  3. confirmation of the schedule (W11);
  4. publishing a new version of the receiver after the code change (W8);
  5. the Afterlib backfill on his Mac and committing the cache (W1); runs can start without it, matching by Meta id plus domain flags;
  6. an OK to add the 25 extra ads to batch-1 rows (W9);
  7. an OK for the first delivered run (W12). No rows are written and nothing is posted before that.
- **Stop points for the build session:** after W8's code (wait for the publish click), after W12's dry run (wait for the owner's review), and before the first delivered run.
