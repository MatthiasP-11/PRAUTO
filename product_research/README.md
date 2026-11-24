# Flow A: Product Research

One of the two automations in PRAUTO (the other is flow B, Funnelish Competitors, [`../competitor_list/`](../competitor_list/)). Commands below are run from the repo root, where the shared `data/` folder is.

PRAUTO finds competitor products worth copying, so nobody has to search for them by hand. It looks for strong Facebook ads that send people to a Funnelish funnel, checks each product against Matthias The Great's rules, and writes the products that pass as rows in the **"Auto PR"** tab of the *Product & Creative Research* Google Sheet. Matthias The Great then ticks Approved, or writes feedback, on every row.

Today the steps are run by Claude in a cloud session, with a person asking for each run. A scheduled routine (Monday and Thursday mornings) is planned once the results are consistently good. Until then, no Slack message is sent and no schedule is set.

---

## What a good row is

A row is **one competitor funnel** that is proven to work, plus the ads that prove it.

1. **A proven funnel.** The winning ad (Ad 1) sends people to the funnel in the row (its ADV/LIS and PP links), and passes the ad rules in full: at least 8 days running, at least 20,000 reach, at least 1,000 reach per day. Stopped ads are allowed.
2. **More ads from the same competitor** for that funnel come next: its highest-reach ads with at least 650 reach per day.
3. **Filler ads** from other competitors only when needed: the *exact same* product (when the creative is hard to edit) or a *very similar* product (when it is easy to swap in ours), also at least 650 reach per day. If fillers are scarce, more of the same competitor's ads are used instead.
4. **5 to 6 ads per row**, all different creatives (no duplicates, no translations), each one fitting our funnel's audience; the funnel's own ads first, then fillers, most reach first.

The full rule list, agreed with the owner point by point (last update 16 Nov 2026), is in [`docs/owner_feedback_rules.md`](docs/owner_feedback_rules.md). Every run follows it. In short:

- **Ad sources:** AdTruffle and GetHookd. Ad 1 lands on a Funnelish page (advertorial, listicle or straight on the order page) and ran in FR, BE, NL, GB, IE, DE, DK, SE, FI, AT or CH. The proven competitors (`docs/winning_funnels_seed.csv`) are checked first.
- **Order page:** fully Funnelish preferred, a Shopify order page also fine. Cheapest offer €65 or less. At most 2 variants (2 colours or 2 sizes, not both; pack sizes don't count). No quiz funnels.
- **Products:** pills and supplements in at most 10% of rows; no food, syrups, e-books or sex products; no own-brand products a supplier can't match; no low perceived value; products in season, worked out from the date of the search (see rule 23). Shoes and clothing are fine with at most 2 variants.
- **Never used before:** no ad already used by the team (the three research tabs, ClickUp's spy-link field, earlier "Auto PR" rows). A product may come back in a later run, never twice in one run.
- **Relaunch or new, per market:** a relaunch for ZA only if we tested it in ZA, for CH only if we tested it in CH; otherwise it's a new funnel (new funnels are for CH only). A product is held back (parked for a later run) only when the exact same product and packaging in a similar funnel is "launched" or "ready for launch" in that market.
- **Run size:** at least 8 rows, at most 10–12 per run during the test phase.

## The "Auto PR" tab

| Columns | Meaning |
|---|---|
| Run date, Approved, Feedback | The tick box turns green when ticked. Feedback is the owner's note; the next run reads it. |
| Kind, Market(s), SKU | Relaunch / Possible relaunch / New funnel (dropdown); ZA, CH or ZA + CH; our SKU for a relaunch. |
| Product name, Category | Category is a dropdown. |
| Products image link, Image | Mary Ann's style: the link plus the picture shown in the cell. |
| Proven competitor | Yes when the competitor is one we took a winning funnel from (`docs/winning_funnels_seed.csv`). |
| Competitor domain, Original country, Competitor price | Original country is a dropdown; the price is the cheapest offer on the order page. |
| ADV/LIS link, PP link | The competitor's advertorial or listicle (empty when the ad goes straight to the order page), then its order page. |
| Ad 1 … Ad 6, each with "active since" (days) and "reach" | Best ad first. A live ad links to the Meta Ad Library; a stopped ad links to AdTruffle (`adtruffle.com/share/<Meta ad id>/scmw83bf`) or, for ads found on GetHookd, to GetHookd's share link (both open without a login). |
| Why it passed, Match note | Plain-language reasons and the catalogue match. |
| Run ID, Row key | Technical: the Row key stops the same product from being written twice. |

The older test rows (12 November) were kept in a tab "Auto PR (test 1)"; that tab no longer exists. The owner's feedback from it is already in `docs/owner_feedback_rules.md`.

## Files

| File | What it does |
|---|---|
| `catalogue.py` | Reads every ZA Space and CH Space task from ClickUp (REST API): SKU, product name, funnel type, status, our own links, competitor links and the ad links already used. Writes `data/catalogue.json` (about 2,091 tasks in 40 s). |
| `gethookd_sweep.py` | Searches GetHookd (second ad source) for ads from shops that use Funnelish, delivered in our countries, EU reach ≥ 20k, ≥ 8 days, duplicate creative variants collapsed, and re-checks each landing page for Funnelish code. Writes `data/<run>/gethookd.jsonl`. About 0.01 credit per ad (a full sweep of ~1,350 ads costs ~14 credits). |
| `meta_search.py` | Searches the Meta Ad Library API by competitor page or keyword without hitting Meta's limit: reads Meta's usage % after every lookup, slows down from 80%, pauses at 85% until the hour frees up. Caches every ad (`data/meta_cache.jsonl`), refreshes running ads, skips stopped ads it already has. `resolve` finds a shop's Facebook pages. Writes `meta_ads.jsonl` and `meta_report.json` (lookups, highest usage %, seconds paused). |
| `sweep.py` | Searches AdTruffle for Funnelish ads under the ad rules. It slices by niche and reach band to get past the 200-result limit, opens every passing ad in full, and writes `data/<run>/` (`sweep.jsonl`, `pass_ids.txt`, `details.jsonl`, `sweep_report.json`). Options: `--max-new`, `--status active\|any` (any = also ads that stopped), `--seen-days`. |
| `auto_pr_receiver.gs` | The Google Apps Script web app inside the sheet (version 10, the live one; published 23 Nov). See "Sheet receiver" below. |
| `keys.py` | Reads a secret from the environment (cloud) or the macOS keychain (Mac). |
| `docs/owner_feedback_rules.md` | The owner's rules, learned from his feedback. Read before every run. |
| `docs/product_research_automation_prd.md` | The design document (PRD): how the full automation will be built, the decisions behind it, and the open items. |
| `docs/memo.md` | Why this project exists and what success means. |
| `docs/cloud_runtime_probe.md` | Proof that every step works from a cloud session (except Afterlib, which blocks the cloud). |
| `docs/winning_funnels_seed.csv` | Our 100 funnels with more than €1k profit and their 76 competitor domains (the proven competitors). |
| `docs/prd_working_notes.md` | The live findings of 12 November that the PRD was built from. |

## Sheet receiver (`auto_pr_receiver.gs`)

Every request is a JSON POST to `AUTO_PR_URL` with `"secret": AUTO_PR_SECRET`.

| `action` | What it does |
|---|---|
| `ping` | Returns the version, the header, the number of rows and the tab's link. Writes nothing. |
| (none) | `{run_id, rows:[{<column>: value}]}` appends rows. A row whose Row key already exists is skipped. "Products image link" also fills the Image cell. |
| `rows` | Returns every row of a tab (default "Auto PR"), including Approved and Feedback. |
| `update` | Adds ads to the empty ad slots of an existing row. Never touches Approved or Feedback. |
| `set_ads` | Rewrites the ads of an existing row in a given order. Never touches Approved or Feedback. |
| `set_fields` | Changes single cells of an existing row (e.g. Kind, SKU, product picture). Never touches Approved, Feedback, Run ID or Row key. (Version 6.) |
| `setup` | Builds the tab layout: tick boxes, green colour, dropdowns, column order. It never repaints a header the owner has styled. |
| `used_ads` | Returns every ad link in the three research tabs (the used-ad record): about 18,000 Meta ad ids and 3,950 Afterlib links. |
| `inspect` | A read-only look at Mary Ann's tab layout. Slow on her very large tab. |
| `tabs` | `{book: "main"\|"tracker"}` lists every tab of that spreadsheet with its size. Writes nothing. (Version 7.) |
| `read_tab` | `{book, tab, start, n}` returns rows of any tab as text, with links hidden behind cell text added. Writes nothing. (Version 7.) |
| `find_shops` | `{domains: [...]}` returns, for each shop, the research tabs of both spreadsheets that mention it, using the sheet's own search (for "Found in" of the competitor list). Stops after about 4.5 minutes and returns the shops it did not reach, to be sent again. Writes nothing. (Version 10.) |

The `comp_*` actions are still in this script from before the competitor list got its own spreadsheet; the competitor list now uses its own receiver (`competitor_list/comp_receiver.gs`).

**After any change to this file, the owner must publish it:** open the sheet's Apps Script project, paste the new code into "Auto PR.gs", save, then Deploy → Manage deployments → pencil → Version: New version → Deploy. The web address stays the same.

Good to know: Mary Ann's tab is very large, so some sheet operations on it are slow, and a request straight after a write can wait up to about 5 minutes. A resend is safe, because of the Row key.

## Running it

```bash
python3 product_research/catalogue.py
```

```bash
python3 product_research/sweep.py data/<run-id> --status any --seen-days 45
```

Then the judged step (Claude, following `product_research/docs/owner_feedback_rules.md`): group the ads into funnels, check each order page with headless Chromium (Funnelish, price, sizes or colours), match against the catalogue, pick the ads, and send the rows to the receiver. Install the browser once per session:

```bash
python3 -m pip install playwright && python3 -m playwright install --with-deps chromium
```

`run.py`, the tests per rule and the scheduled routine are planned work items in the PRD (section 12).

## Limits

- **GetHookd credits:** the token is a network secret of the cloud environment (the proxy adds it; no environment variable). About 800 credits on 14 Nov; searches cost 0.01 per ad, single-ad lookups and image downloads are free.
- **Meta Ad Library API:** token saved 17 Nov as a network secret for graph.facebook.com (the proxy adds it). `ads_archive` gives every EU and UK ad by keyword or by Facebook page, with reach and start/stop dates (UK reach is added up from Meta's per-country breakdown; CH has no reach data); no landing-page link (only the shown domain) and no pictures; the picture is checked on the public Ad Library page (facebook.com/ads/library/?id=…, opens in headless Chromium without a login) or through AdTruffle/GetHookd.
- **AdTruffle budget:** at most 2,000 new ads a day through the API, and 20,000 a month fair use, shared with the team's own app use. A wide sweep costs about 500. Ads already opened are free.
- **Afterlib blocks the cloud on purpose.** Afterlib links in the used-ad record are resolved on the owner's Mac into a cache file (planned). Until then, the used-ad check relies on Meta ad ids, and an ad from a shop matching an unresolved Afterlib link gets a warning in its row.
- **The pool:** AdTruffle alone gave only a few new rows per day; GetHookd adds a much larger pool (369 funnels after exclusions on 14 Nov). Most candidates still drop out on the owner's rules (sizes, price, pills, products we already run).

## Secrets

Secrets are never stored in this repository. The code reads them from the environment it runs in (the Default cloud environment, or the macOS keychain on the Mac): `ADTRUFFLE_KEY`, `CLICKUP_TOKEN`, `AUTO_PR_URL` and `AUTO_PR_SECRET`. `data/` (at the repo root, shared by both automations) holds run data and is not committed.
