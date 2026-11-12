# Product research automation: beginning state (PRD Phase 1 working notes)

_Working notes for `/prd _admin/memos/product_research_automation.md`, observed live on 2026-11-12. These notes are folded into the PRD's §1 and §11 when it is written, and the file is then deleted._

## Decided by Matthias The Great during the PRD (2026-11-12)
- **Delivery:** each run writes its rows to a new tab, "Auto PR", in the Product & Creative Research sheet. The tab has an approve checkbox and a feedback column. The run then posts a short message in #product-research linking to that run's rows. Mary Ann's manual tab "Prod research B&H" is left untouched.
- **Reach is required, so ads shown only in CH or NO are excluded.** An ad counts only when Meta publishes reach for it (EU countries, and the UK if the API returns it). An ad that runs in CH and also in an EU country still counts, judged on its published reach. An ad shown only in CH and/or NO can never pass, so the run does not look for it.
- ~~Ad data comes from the official Meta Ad Library API only~~ **Superseded the same day:** ad data comes from AdTruffle and Afterlib for now. The Meta Ad Library API may be added later, and T-004 is parked. Findings so far:
  - AdTruffle advertises "MCP and API" access on its Growth and Pro plans. On Growth, MCP calls spend the same credits as the app (1 credit per ad shown the first time); Pro is unlimited. Read in the account (the built-in browser is signed in to powelecom@gmail.com):
    - **MCP URL:** `https://api.adtruffle.com/mcp`, OAuth sign-in with no key. It is added as a Claude custom connector (Settings → Connectors → Add custom connector). It is described as having the "same feed and filters as the app". There is also an API page (settings/api), not yet read.
    - **Plan: unlimited**, with fair use of 20,000 unique ads a month, resetting on the 5th (next 5 Dec 2026). The team already uses about 285 ads a day in the app (2,278 from 5 to 12 Nov), so the automation's runs share the 20k with that.
    - **Each feed card shows:** active status, start date and days running, the EU/UK delivery regions, **reach** (e.g. 12.8K), the delivery country list, niche, audience age, the page name, the active ad count of the page, the duplicates ("Ran as 2 ads"), the copy and the landing link.
    - **Filters:** Status, Reach, **Technology (includes `funnelish`, URL param `tech=funnelish`)**, Niche, Language, Country, Ad age, CTA, Format, Audience age, Run time, Ad copy length, Duplicates. Sorts: reach, added, start, running, duplicates. If the MCP exposes the Technology filter, the Funnelish check and the reach rule are done by AdTruffle itself.
    - **MCP connected and probed on 2026-11-12** (claude.ai connector; tools `search_ads`, `get_ad`, `find_similar_ads`, `get_page`, `get_page_ads`, `get_store`, `get_store_ads`, `list_filter_options`, `get_usage`, `list_folders`, `list_saved_ads`, `save_ad`).
      - `get_usage`: plan pro, fair use 20,000 a month, **API/MCP daily limit 2,000 new ads**, rate limit 60/min and 10/s.
      - `search_ads` filters: `technologies:["funnelish"]` (Funnelish detected on the landing page; the store's platform is a separate field, `store_technology`, which fits the owner's rule that the checkout does not count), `countries` (EU + GB + CH; **NO is not offered**, which matches the exclusion), `min_reach` (EU+UK reach), `running_days_min`, `status` (live = started in the last 30 days; active = every running ad; the library keeps ads seen in the last 60 days), and the sorts. 25 per page with a cursor that expires after 15 minutes.
      - Ad fields: id (`ad_<hex>`, AdTruffle's own), page {id `pg_<hex>`, name}, landing_url/domain, store_domain, technology, product_type, niche/subcategory, language, reach, reach_eu, reach_uk, reach_7d, copies, copies_reach, countries, started_on, age_days, active, media thumbnail/video URLs.
      - `get_ad` adds **`ad_library_url` (the Meta Ad Library ID, e.g. ?id=938515882390137)**, copy_ads (AdTruffle IDs of the copies), reach_history, landing_page {title, product_summary, marketing_angle, price, currency}, live and expired_at. Seen: an ad that `search_ads` lists as active=true returns live:false with expired_at 2026-10-02 from `get_ad`. Price was null on a quiz funnel.
      - `find_similar_ads` returns the same product from other stores across languages, with `similarity` (0–1) and `match` (same_product or related). Tested: an emergency car tool returned 4 same_product matches (FR, DE, NL) and 1 related (UK).
      - `get_store` keys on the store domain an ad names. `vitalaura.dk` returned not_found, so the proven-competitor domains do not map 1:1 (coverage being measured).
      - The live feed holds 21,026 ads, of which 802 are Funnelish.
      - **Pool probe** (helper, 150 ads, 6 pages of status=active + Funnelish + 11 countries + min_reach 20k + running_days_min 8, sorted by reach; not exhausted). Raw data is in the session scratchpad, adtruffle_pool.json.
        - The pool covers 49 pages, 32 stores and 58 product_type strings. product_type is free text with near-duplicates.
        - 133/150 pass reach/age_days ≥ 1000. 32/150 have UK reach. Health accounts for 76/150.
        - A few stores dominate: safe-pro.co has 30 ads. The run must cap ads per store (the `max_per_page` filter) and group by product.
      - **Defects found (the design must re-check locally, not trust the filter):**
        - (a) `running_days_min` lets through ads whose own age_days is 4–9, so the ≥8-day rule is re-checked from `started_on`.
        - (b) `reach_desc` sorts by copies_reach, so reach is re-checked on the ad itself.
        - (c) `get_ad` returned live:false with a past expired_at for 14/15 ads that search lists as active, while their reach_history kept rising. "Live" is unreliable both ways, so a run judges activity by last_seen_on and the reach_7d growth.
        - (d) **Price is unusable for the €60 rule:** it was null on 7/15, and the 8 values (€23–€300) are not 1-piece prices. The price has to be read from the landing page itself.
      - **Cost:** about 1 credit per new ad, and get_ad is free after a search has unlocked the ad. The probe used 59 credits, since most of its ads were already unlocked today by the team's app use.
      - **Proven-competitor coverage** (helper, all 76 domains; CSV is in the session scratchpad, adtruffle_coverage.csv):
        - `get_store` finds 31/76; 24 of them have active ads now. Two more were found on subdomains: m.rheinwing.de and try.olavita.co.
        - **43/76 are not known to AdTruffle at all, including the top source kylariblog.com** (whose domain is now parked) and vitalaura, hombela, fleuvia and infinitelove-bcn. AdTruffle store records start on 2026-09-26, so its history covers about 7 weeks.
        - 25 of the known stores are tagged Funnelish. They hold 1,293 active ads, 643 of them evolve-paris.fr's (Shopify).
        - The `url` scope also matches the copy and page names (false hits on "luftrein" and "lina"), so any domain match must be checked against landing_domain locally.
        - Store reach_total covers only the ads running now.
      - **Relaunch probe** (helper; notes are in the session scratchpad, relaunch_probe.md):
        - **Catalogue:** ZA has 1,180 parent tasks (1,034 BHP numbers, effectively starting at BHP239). CH has 911 parent tasks (708 CHP numbers). Product names repeat across SKUs (EyeLift = BHP481/718/891), some CHP numbers carry two products (CHP275, CHP298 and about 10 more), and BHP129 and CHP129 are different products.
        - ClickUp marks relaunches already: "RELAUNCH n" in ZA, PP2/ADV3 suffixes in CH, and a numeric "Relaunch Tracker" field (615564cb-f852-4f02-a7d2-14eb853af84a).
        - **Own pages are live:** ZA 16/17 links return 200 and CH 12/12. Our hosts return a true 404 for missing pages. Competitor links: ZA 65% at 200, CH 83%.
        - **Matching:** hebratis.com CHP027 matched by exact competitor URL. favelins.com (weed killer, BHP1340/CHP1340) matched by content only, because the competitor renamed the slug. lunesouri.fr runs the same product as our CHP236 Rootiva (copied from nourifine), which only content reveals. Exact URL matched 1 of 3.
        - **`find_similar_ads` "same_product" follows the ingredient, not the product.** For a hyaluronic joint cream it returned oral supplements and face creams. So each extra ad is judged before it joins a row.
        - `get_store_ads` on primeprometics.com fails with an MCP JSON parse error on its third ad, so the run must survive a failing store.
        - One `get_task` with custom fields costs 6–8k tokens (the rich-text spy-link field), so a 2,091-task catalogue through the MCP is too costly. A cheaper ClickUp read path is needed for the catalogue.
      - **Price on the landing page:** an advertorial's HTML has no price; its CTA leads (in the browser) to the order page. The safe-pro example offered 2x €35.99, 4x €44.99 and 6x €59.99, with no 1-piece option. Sales pages fetched over HTTP list several bundle prices (mynuvira CHF 29/60/…).
      - **Afterlib used-ad matching:** a share link gives the ad text, the landing domain and Meta's page id and collation id. AdTruffle gives the ad text, the landing domain and (via get_ad) the Meta ad id. So used ads are matched on the Meta ad id (FB links) or on the same landing domain plus normalised opening copy (Afterlib links). Tested on the used Afterlib link of CHP1153 (novastorex.com ear cleaner): that ad is not in AdTruffle, so it cannot come back as a candidate.
  - Afterlib: no MCP and no public API found, neither in the connector directory, by web search, nor on afterlib.com. Its share pages open without a login (see below). Its private API was refused by the session's safety check.
- **v1 uses AdTruffle only for finding ads (decided 2026-11-12).** Each run searches AdTruffle's whole Funnelish feed under the rules, and the proven competitors AdTruffle tracks (26 active of 76) rank first. Afterlib is used only to recognise used ads (via the share links in the used-ad record). The Meta Ad Library API for the 43 untracked proven competitors is a later addition, triggered if the runs fall short of 12+12.
- **Price rule (decided 2026-11-12):** the check uses the cheapest offer a buyer can pay on the competitor's order page. A product fails only when even that offer is above €60 (or the CHF/GBP equivalent).
- **Cadence (decided 2026-11-12):** run as often as useful at the start ("we can speed up in the beginning now") to get results quickly, then settle on Monday and Thursday. Matthias The Great wants the first real run right after the runtime test passes. The automation does not exist yet, so the first run is the PRD's end-to-end dry run, delivered for real.
- **The proven-competitor seed is the winners analysis**, not the sheet tabs. Its 100 funnels (76 competitor domains, €615,623) are saved in `winning_funnels_seed.csv` beside this file, copied from the artifact https://claude.ai/artifact/KzAhW84vQAiTLM2ceEAeB6. The sheet tabs "Proven Competitors" and "Mary Ann Competitor store/page" stay available as a source of page IDs.

## Kind of thing built
A tool. Nothing in the workspace runs today. All five areas are knowledge-only, and `funnel-launches/` holds only its CONTEXT.md. The tool will live in `funnel-launches/` and owes a CONTEXT.md update (Kind: tool, Proved by: tests), plus tests per `testing_standard.md`.

## Systems, as observed

### Meta Ad Library API (official, `GET /v21.0/ads_archive`): blocked
- META_TOKEN in the keychain is valid. It is a USER token from the app "Ads Tracking" (2377570423055560), with scopes `ads_read` and `public_profile`, and it expires on 2026-12-22.
- `ads_archive` with ad_reached_countries DE, GB, CH or NO returns error code 10, subcode 2332002: "Application does not have permission for this action … follow the steps at facebook.com/ads/library/api". The owner's Facebook account has not completed the Ad Library API identity confirmation.
- So the official API is unusable until Matthias The Great completes that step.

### Meta Ad Library website (public, works without a login in the built-in browser)
- **Page listing:** `/ads/library/?active_status=active&ad_type=all&country=ALL&view_all_page_id=<page_id>&search_type=page&media_type=all`. The HTML embeds JSON (`search_results_connection`) holding the total count (LediBelle: 126 active), 24 results per load, and an end_cursor for paging. Each result carries `ad_archive_id`, `collation_id`, `collation_count` (copies of the same creative), `is_active`, `start_date` (unix), `end_date`, `page_id`, `page_name`, and in its snapshot `link_url`, `caption` (domain), `body`, `title`, images and videos. `reach_estimate` is null in the listing. Reach is not in the listing.
- **Reach per ad:** shown only in the ad's detail view, under "Transparency by location":
  - Ad shown in the EU (an AT+DE+LU ad): "European Union … Reach 11,839" and "19,875", with breakdowns by country, age and gender. ✅
  - Ad shown in the UK only (Library ID 1809695850188367, The Everyday Store): "United Kingdom … Reach 23,550". ✅ UK has reach.
  - Ad shown in CH only (Library ID 1085435107714620, Voltaren CH): no "Transparency by location" section at all, so no reach. ❌
  - Ad shown in NO only (Library ID 684892994555689): no transparency section, so no reach. ❌
  - Note: the country=CH filter also returns ads targeted only at DE and AT, so the filter is not a reliable "shown in CH" test.
- Reading the website by automation is not Meta's sanctioned route (that is the API above). At scale it is fragile and may meet a CAPTCHA (`xfb_ad_library_is_captcha_required` is in the payload, false today).

### Afterlib share links → Meta ads: proved
- A share link (`app.afterlib.com/sharableAd?ad_id=<uuid>&affiliate_link=…`) opens without a login. The rendered page shows the shared ad first, then "More shared ads". Each card carries `data-collation-id` (Meta's collation_id), `data-page-id` (Meta page ID) and the site domain. For example, uuid 019bbc52-… gives collation 2000238293820258, page 1812872988934690 and ledibelle.de. The card also shows Afterlib's own reach-like number (218.8K) and a spend estimate.
- Meta's page listing for the same page holds the same collation_ids, each mapped to its ad_archive_ids. For example, collation 1325052832771069 maps to ads 1601835041042764 and 26711858228498405. ✅ An Afterlib collation_id is Meta's collation_id.
- A deep link `/ads/library/?id=<ad id>` does NOT expose the collation_id in its HTML, so FB links can be compared only by ad ID. Comparison works at the group level: when a candidate group contains any used ad ID, or its collation_id is a used collation, the candidate counts as used.
- Afterlib's private API (`api.afterlib.com/product/v1/rpc/ads/getSharedAd`) was not called. The session's safety check refused it as circumvention, so the design reads the rendered share page only.
- ClickUp descriptions and the Meta_ad_keywords_V2 tab also hold an old numeric Afterlib format (`sharableAd?ad_id=766669318`). It is not probed yet.

### Funnelish detection from page code: proved on 2 pages
- Our own `mynuvira.ch/WaxClean-adv/adv` and the competitor `bazaria-il.com/liverpure/order` both contain `img.funnelish.com` (179 and 210 hits) and `funnelish.session` (6 and 20 hits). The Shopify store home page fleuvia.com contains neither.
- Plain HTTP fetches fail on some sites: funnel.alpenwolken.de returns 403 and infinitelove-bcn.com returns 429. Those need a real browser.
- Older funnel links of our own return 404 (michelle-smit.com/youthblend-LIS/advertorial, mynuvira.ch/lungcare/sales). Old kylariblog.com redirects to a parked domain. So reference copies of old funnels are incomplete. How complete they are is not measured yet.

### ClickUp (MCP connector, workspace 90151077282)
- Lists: "ZA Space" 901510271908 (BHP SKUs) and "CH Space" 901521927420 (CHP SKUs).
- The task name is `[initials - ]SKU - ProductName™ - FunnelType[n]`. Fields: Competitor ADV (2524fa62-…), Competitor PP (7d15d72a-…), ADV link (fdf0f34f-…), PP (Product Page) link (8186b9e1-…), "FB/Spy Advertisement Links" (a004f2b9-…, holding FB and Afterlib links, one per line), Funnel ID (5eb4c604-…, now filled on new tasks, e.g. 1286106), Product Category, and "Type of FUNNEL" (New Product Funnel / Full Remake / Partially Edit / Relaunch).
- Gotchas: SKU search matches substrings, ad subtasks share the SKU, the Country field is unreliable, and some competitor fields are empty or point at our own site.

### Google Sheets (read through the built-in browser with the gviz CSV fetch, signed in)
- Product & Creative Research (1h56xjQbitDL8vC07Q0IRm4nJ9hH2m2uHqopSI515CEo). Tabs: Prod research B&H, Creative research B&H, Ecowatt, CNY Creative Research, Winning Products, TEST, PROVEN research, Proven Competitors, Shopify Hacks, Patterns in CH, Meta_ad_keywords_V2, Competitors, Mary Ann Competitor store/page, Meta_ad_keywords, Competitor list funnelish, Shop list FB, Viral video hooks, Image ad templates, Import_data, Import_BH.
  - "Prod research B&H" columns: (date), Approved or not, Destination Country, M's Feedback, SA Already tested or not?, CH Already tested or not?, SA SKU, CH SKU, SA Brand Name, CH Brand Name, Products image link, Image, Researcher, Source, Original Country, AD 1: Active since, Ad 1: reach, Ad 2: reach, Key words, Method, Category.
  - "Creative research B&H": one column per SKU with ad links below it, mixing FB and Afterlib links, with a colour legend.
  - **Reusable for the competitor list:** "Proven Competitors" (150 rows: competitor link, page name, number of active ads, country, winner type, up to 9 FB Ad Library links with view_all_page_id), "Mary Ann Competitor store/page" (258 rows, same shape), "Competitor list funnelish" (97 rows: website, page names) and "Meta_ad_keywords_V2" (230 rows of search keywords).
- Creative_Research_Tracker_Official (1P_s2OENIiEpamxcaalG11mYXNJ2TVp2bP02sFaOfoeM), tab "Creative Source Tracker": A–R, with E = Original Ad Link. It has 8,711 rows with links, of which 6,895 are FB ads/library and 1,815 are other links, mostly Afterlib uuid links.
- Scaling sheets: ZA 1xjSYn4rWei3EP7MfJO2XyNOq61wDzFobsCMqMVblN9c and CH 1CdswlzciEEl3-K8N75smQzZY2ydeM71LDgXlli8lzsY. They have one tab per funnel (SKU_type) and carry no product names.

### Winners analysis (proven competitor seed)
- 76 domains plus 2 placeholders. The list is in the artifact https://claude.ai/artifact/KzAhW84vQAiTLM2ceEAeB6, and the scratch file winners_with_competitor.csv is in another session's /private/tmp folder, which will not survive. Domains only, no page IDs.

## Open assumptions (must be empty before the PRD is approved)
1. ~~Meta Ad Library API~~: dropped for v1 (AdTruffle only). Items about API reach, UK, timing and page IDs fall away with it.
2. ~~CH/NO-only ads~~: excluded (decided).
3. ~~Reference copies of our funnels~~: own pages are live for 94% (ZA) and 100% (CH) of a sample, and our hosts return a true 404 when a page is gone.
4. ~~Shopify name fallback~~: the connected Shopify is the ZA store michelle-smit.com (ZAR). `search_products` with `sku:BHP118*` returned the product "BreathEase™" with productType "BHP118", so the fallback queries `product_type:<SKU>`. The CH store is not connected through this connector; CH SKUs fall back to blank plus a flag.
5. ~~Runtime~~: proved (below).
6. ~~Slack~~: #product-research = C09ENLDKMNU (private).
7. ~~Writing the "Auto PR" tab~~: proved on 2026-11-12.
   - The Apps Script web app `funnel-launches/product-research/auto_pr_receiver.gs` is installed in the sheet's bound project "Automate Date (search)" (script id 1GRMah7gGEls6u4vQ-iQBZ1vVPbRK5uqdKNn3RzJDBaGXsNUkq8Zz4UsP), with the file "Auto PR.gs".
   - It is deployed as a web app (execute as the owner, anyone can call it). The URL is in the keychain as AUTO_PR_URL, and the shared secret as AUTO_PR_SECRET; the same value is a Script property.
   - A ping with the secret returned ok and the 28-column header, and created the "Auto PR" tab with 0 rows. A ping with a wrong secret returned `unauthorized`.
   - Writing the same row twice (Row key dedupe) is not yet exercised.
8. **Catalogue read path:** ClickUp through the MCP costs 6–8k tokens per task with custom fields, which is too much for 2,091 tasks. The plan is the ClickUp REST API with a personal token in the keychain (owner creates the token). Not yet probed.
9. **End-to-end dry run on today's data:** not yet run.

## Runtime (proved 2026-11-12)
A one-off scheduled Claude task (run as a scheduled run, default permission mode) passed every check. The details are in `runtime_probe_result.md`:
- AdTruffle get_usage worked.
- ClickUp filter_tasks on CH returned 100 tasks.
- Slack read #product-research (C09ENLDKMNU).
- The Drive tools are present.
- The built-in browser opened an Afterlib share link and read collation 1410008421345361.
- The keychain was readable.
- curl got a 200.

The test task was deleted afterwards. A scheduled run started by "Run now" may ask for tool approvals once; they are stored on the task.

## First real run, 2026-11-12 (in progress)
- **ClickUp REST:** the token in the keychain as CLICKUP_TOKEN (44 chars) works. `catalogue.py` reads all 2,091 tasks in 35 s → `data/catalogue.json`. That is 1,742 SKUs; own links on 2,049; 7,019 used FB ids and 1,091 Afterlib ids from the "FB/Spy Advertisement Links" field. Only one name doesn't parse ("CHP 1373").
- **Used-ad record via the sheet script** (`action: used_ads`), 43 s. The Creative Source Tracker gives 6,929 FB links and 1,711 Afterlib links. Creative research B&H gives 4,104 and 1,477. **Prod research B&H: only the top 4,000 rows, and only rows whose Researcher (column M) is Mary Ann** (owner's rule, 2026-11-12); that is 3,906 rows, with links in "Winning FB link", "Other creatives link" and "Spy link". Distinct: 18,044 FB ids and 3,950 Afterlib ids, 1,457 of them with a store domain.
  - Reading all 51,720 formatted rows hit "out of memory" in one read, and the 6-minute web app limit in chunks.
  - **Each change to the script needs a new version published** (Deploy → Manage deployments → pencil → New version). Synthetic clicks don't open Google's deploy menu, so the owner clicks it.
- **AdTruffle sweep:** 8 pages returned exactly 200 ads and then next_cursor was null, which looks like a result cap. 155 pass the local rules (1 failed the age check, 20 the reach per day, 29 the last-seen check). 15 are already used by FB id, leaving 140 ads, about 46 store+type groups and roughly 30 products. A per-country split is being tested to get past the cap. Cost: 22 credits.
- **Rule added by the owner (2026-11-12): avoid products with many variations.** A product is rejected when the buyer must choose a size or a colour on the order page (shoes, clothing, compression sleeves or insoles in sizes, items in several colours). A bundle or pack-size choice is not a variant.
- **Funnelish check, verified by page code (owner doubted the AdTruffle tag).** All 28 landing domains of this run's candidates load their page images from img.funnelish.com, mostly 13–676 times per page, and most also carry funnelish.session. Two pages have only 1–2 hits: get.heilkompass-magazin.de and pureglowde.com. So AdTruffle's `technologies: funnelish` tag held on 28/28 here. The run still re-checks the page code itself and drops a page with no Funnelish marker; a page with only 1–2 hits is flagged.
- **Runtime decided (owner, 2026-11-12): runs in the cloud, code in the GitHub repository "PRAUTO"** (link not yet given; the gh CLI is not installed on the Mac). This supersedes "scheduled task on the Mac". It is to be probed:
  - (a) a cloud Claude routine (the `/schedule` skill) with the PRAUTO repo, versus GitHub Actions. Claude is needed for the judgement steps (product grouping, relaunch match, price reading), which favours a cloud routine;
  - (b) the claude.ai connectors (AdTruffle MCP, ClickUp, Slack) inside a cloud routine;
  - (c) a headless browser (Playwright) in the cloud sandbox for order-page prices and Afterlib share pages;
  - (d) where the secrets live (ADTRUFFLE_KEY, CLICKUP_TOKEN, AUTO_PR_URL, AUTO_PR_SECRET), as cloud environment secrets instead of the macOS keychain.
- **First run delivered:** batch 1 is 18 rows (10 relaunch, 8 new) in "Auto PR", rows 2–19. Resending all 18 was skipped by the Row key dedupe, as proved. Posted in #product-research (ts 1794511204.634189) with the owner's OK. The full sliced sweep (`sweep.py`, AdTruffle REST API with key ADTRUFFLE_KEY) saw 951 ads, 443 passing, 82 stores, in 7.5 min; credits 2,425 → 2,629.
- **PRAUTO repository connected (2026-11-12):** https://github.com/MatthiasP-11/PRAUTO is private. The Mac reaches it with a fine-grained token stored by git's osxkeychain helper; the token is limited to PRAUTO with Contents: read and write, and Metadata. The local clone is `funnel-launches/prauto/`, which the workspace git ignores.
  - Commit e026f3e pushed to main: `catalogue.py`, `sweep.py`, `auto_pr_receiver.gs`, `keys.py` and the README. `keys.py` reads secrets from environment variables first and the macOS keychain second. `data/` is not committed.
  - `funnel-launches/product-research/` still holds the run data (`data/`) and the original copies of the scripts.
- **Batch 2 delivered:** 29 rows (18 relaunch, 11 new) in "Auto PR" rows 20–48, run_id 2026-11-12-b2. Together with batch 1 that makes 47 rows today (28 relaunch, 19 new).
  - Rejected: 33 used ads (3 of them via Afterlib copy match), 7 with variants, 7 over €60, 1 not Funnelish, 1 page returning 404.
  - 25 extra ads were found for 13 batch-1 rows (`extra_ads_for_batch1.json`). The receiver can only append, so it needs an update action to add them.
- **Cloud test 1** (before the keys; network on the default allow-list):
  - The repo cloned, Python is 3.11.18, and all three connectors worked from the cloud: AdTruffle get_usage, ClickUp filter_tasks (100 tasks) and Slack read_channel.
  - Every direct HTTP host was refused with "CONNECT tunnel failed, response 403", and the Playwright Chrome download failed for the same reason.
  - The owner then added the four secrets to the Default environment's variables and set its network access to Full. Only the owner uses this account, which is why the secrets may sit in the environment variables, whose UI warns that everyone using the environment can see them.
