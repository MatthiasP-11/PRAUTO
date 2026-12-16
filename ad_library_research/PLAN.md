# Flow C: Ad Library Research, plan (approved by the owner on 23 Nov 2026)

_Written 2026-11-23 from the owner's decisions in chat that day; open questions answered the same evening (section 9). Build progress: see [`README.md`](README.md) in this folder. The owner's newest words win._

Name (owner, 23 Nov): **flow C, "Ad Library Research"**. Folder `ad_library_research/`. Tabs: **"Ad Library Research"** (results) and **"Activity log"**.

## 1. What flow C does

Flow C finds new winning products the way flow A does, but it starts from the **competitor list** (flow B's "Funnelish Competitors" tab) instead of a general ad search. For each shop on the list it pulls the ads of the shop's Facebook pages from the **Meta Ad Library**, keeps the strong ones, checks them against the owner's rules (section 7) and writes the products that pass as rows in a new tab.

Why: flow A found too few new winning ads, because it searched AdTruffle and GetHookd and hoped to hit Funnelish shops. The list already holds 1,907 known shops, nearly all with their Facebook page IDs.

## 2. How the three flows relate

- **Flow A (Product Research)** stays as it is. It will probably become redundant, but it is not removed (owner, 23 Nov).
- **Flow B (Funnelish Competitors)** keeps the list up to date. It runs 1–2 times a week and only adds: new entries are marked, nothing is overwritten.
- **Flow C** only **reads** the list. It never changes the "Funnelish Competitors" tab. Flows B and C are never combined into one run.

## 3. Sources

| Source | What flow C uses it for |
|---|---|
| Competitor list ("Funnelish Competitors" tab) | The shops, their Facebook page IDs, tier inputs (Active, Proven competitor, Status), main niches (to aim a run at a category), other stores. |
| **Meta Ad Library API** (main source) | Every ad of a page: start and stop dates, reach (EU reach plus UK reach from the per-country breakdown; nothing is counted twice, checked 23 Nov), ad texts, shown domain. It does not give the landing link or the picture. |
| Public Meta Ad Library page (opened in a headless browser, no login) | Whether an ad is still **available** (the creative still shows), its picture or video, and its landing link. |
| **Adheart** (when needed) | The landing link and creative when Meta's page doesn't show them, and the ad link for ads no longer available on Meta (rule 27). |
| The funnel pages themselves (headless browser) | Funnelish proof, order page, cheapest price, variants, product picture. |
| ClickUp (ZA and CH Spaces) | What we already sell or tested: relaunch or new, held back, SKU. |
| Used-ad record | Rule 25: the three research tabs, ClickUp's spy-link field, "Auto PR", and flow C's own tab. |

AdTruffle and GetHookd are not used by flow C (they will be removed soon).

**Research order (owner, 23 Nov): Meta Ad Library first, then Adheart.** Meta finds the strong ads and gives their reach (only Meta has reach: Adheart had it for under 3% of ads). Adheart then gives each ad's real landing link and creative, matched by the Meta ad ID (it found them for 148 of 184 candidates, 116 of them taken down by Meta). The public Ad Library page is the fallback for visible ads Adheart doesn't know. Tested 23 Nov on 38 pages: Adheart misses 61 of the 286 ads with 20,000+ reach; most ads only Adheart has are older than 200 days or have no reach.

## 4. Tiers

The tier is worked out from the list at the start of each run:

- **A** = Funnelish confirmed, Proven competitor and Active (the first tier, owner 23 Nov).
- **B** = Active, Funnelish confirmed or Probably Funnelish, not proven (mostly dropshippers).
- **C** = Proven competitor and Active, but not Funnelish confirmed.
- **B and C switched (owner, 27 Nov):** until 27 Nov, B was the proven shops that aren't Funnelish and C the Funnelish shops that aren't proven.
- **D** = everything else.

Today (23 Nov): **A 153 shops**, **B 233**, **C 189**, **D 1,332**. A shop that isn't Funnelish can't give Ad 1 (rule 1), but its ads can still serve as fillers.

The owner's decision was to show the tiers in the competitor list. Because flow C never writes to that tab, the **Tier column is written by flow B** (see section 6).

## 5. One run, step by step

1. **Run ID.** Each run gets an ID, for example `C-2026-11-24-1`.
2. **Pick the pages.** Read the list and the activity log. A page is due when it was never checked, or its last check was at least **7 days ago (tiers A and B), 14 days (tier C) or 30 days (tier D)**. Order: A, then B, then C, then D. Until every A, B and C page has been checked once, no D page is checked. A run that stops halfway carries on from the log next time. A run can be aimed at one category through "Main niches" (for example only winter products).
   - **Order inside a tier** (owner, 23 Nov): first the shops the owner named as winners and the shops on the owner's proven lists (`winning_funnels_seed.csv`), then the shops with the most Facebook pages.
   - **Shop by shop:** all pages of one shop are checked together. A shop without a Facebook page ID is noted in the log and skipped.
   - **Pages shared by several shops** (2,724 on 23 Nov): usually the same competitor using their pages for several of their shops (owner, 23 Nov). Such a page is pulled once per run, the first time one of its shops comes up, and its ads are sorted to each shop by the domain the ad shows.
   - **Pages with no ads** (owner, 23 Nov): a page with no ads in the last 200 days gets the note "no ads" in the log and is next checked after **30 days**, whatever its tier. Still empty then: next check after **90 days**. As soon as it shows ads again, it goes back to its tier's gap. An empty page is never removed from the competitor list. **When a page is still empty after the 90 days, ask the owner** whether to start skipping such pages; never skip them without that answer.
3. **Pull the ads** from the Meta Ad Library, 10 pages per lookup, with the existing speed control (`meta_search.py`) so Meta's hourly limit is never hit. First check of a page: the last 200 days. Later checks: only ads that ran since the last check.
4. **Find Ad 1 candidates:** at least 8 days running, at least 20,000 reach, at least 1,000 reach per day, in one of our countries (rules 2 and 5).
5. **Open each candidate** on the public Ad Library page: available or not, creative, landing link (Adheart if Meta doesn't show it). Ad 1 must land on a Funnelish page (rule 1).
6. **Check the funnel:** order page, cheapest price, variants, no quiz (rules 15–18).
   - To reach the order page, click any visible button or link on the advertorial; they all lead to the order page (owner, 24 Nov). Never click hidden copies of buttons. When a button opens the order page in a new tab, follow that tab.
   - The order page may be on another address, e.g. a Shopify product page (allowed by rule 15 when the advertorial is Funnelish). An advertorial can first lead to a second article: follow up to 3 steps.
7. **Check the product:** rules 19, 20, 23, 24, the "did not work" list.
8. **Used before and relaunch or new:** used-ad record (rule 25), ClickUp match (rules 32–34, 40).
9. **Fill the row to 5–6 ads:** the competitor's own ads first, then fillers, first from other shops on the competitor list, then further (rules 8–14).
10. **Links** (rule 27): the Meta Ad Library link when the ad still shows there (active or inactive); Adheart only when Meta shows the "later disabled" notice or "Ad isn't in the Ad Library".
11. **Write each row** to the results tab as soon as it is done, and **write each page** to the activity log as soon as it is checked, so a stopped run loses nothing.
12. **Short summary** for the owner: pages checked per tier, ads pulled, rows written, what dropped out and why.

Run size: **the test run stops at 10 rows** (owner, 23 Nov). Later runs: at least 8, at most 10–12 (rule 35).

## 6. Sheet changes (all in the "Funnelish Competitors" spreadsheet)

**New tab "Ad Library Research"** (next to "Funnelish Competitors"). **Same layout as the "Auto PR" tab** in the Product & Creative Research spreadsheet (owner, 23 Nov): same columns (Run date, Approved, Feedback, Kind, Market(s), SKU, Product name, Category, Products image link, Image, Proven competitor, Competitor domain, Original country, Competitor price, ADV/LIS link, PP link, Ad 1–6 each with "active since" and "reach", Why it passed, Match note, Run ID, Row key), plus **Tier**. Tick box, green colour and dropdowns as in "Auto PR".

**New tab "Activity log".** One line per page checked: Run ID, date, shop domain, Facebook page ID, tier, ads pulled, Ad 1 candidates, rows written, result note, next check due.

**Competitor list tab, written by flow B (not by flow C):**
- **Added on**: the date a shop first came into the list; never changes. For the 1,907 rows already in the list it is filled with their "Checked on" date (owner, 23 Nov). Rows added in the last 7 days get a light colour automatically, based on that date.
- **Tier**: A, B, C or D, by the rule in section 4, updated whenever flow B updates a row.

**Receiver:** `comp_receiver.gs` today writes only to the "Funnelish Competitors" tab. It needs a new version that can set up and write the two new tabs and set the automatic colour. The owner publishes it (short steps will be given).

## 7. Rules for flow C

These are the owner's rules from `product_research/docs/owner_feedback_rules.md`, with the changes of 23 Nov. The original numbers are kept so the two lists can be compared.

**Dropped:** 1 (sources; only the Funnelish part stays, see below), 3 (proven competitors first; replaced by the tiers), 21 (too branded), 22 (low perceived value).

**Where to look**
- **1 (Funnelish part kept).** Ad 1 lands on a **Funnelish** page: an advertorial or listicle, or straight on a Funnelish order page. Check the page code yourself. A Shopify advertorial or product page is never allowed for Ad 1. **Funnelish only (owner, 16 Dec):** Ad 1 must come from a Funnelish funnel. Other page builders (WordPress, ClickFunnels, CheckoutChamp, PageFly, GemPages) are left out, also when they have an advertorial or listicle (tested 15 Dec, rows 122–136: most were too branded).
- **2.** The ad ran in FR, BE, NL, GB, IE, DE, DK, SE, FI, AT or CH. **GB counts, with its reach** (EU reach plus UK reach, not counted twice). An ad shown only in CH or NO has no reach figure and cannot be Ad 1.
- **2a. German first (owner, 27 Nov):** searches in German-language markets (DE, AT, CH) come before searches in English-language markets (GB, IE).

**The row is built on a proven funnel**
- **4.** Ad 1 is the winning ad, and the funnel in the row is always Ad 1's funnel.
- **5.** Ad 1: at least 8 days running, at least 20,000 reach, at least 1,000 reach per day. **Kept as is (owner, 24 Nov).**
- **5a. Recent winners first (owner, 24 Nov):** first products whose Ad 1 **ran in the last 30 days** (still running, or stopped in the last 30 days); when all of those are rows, the ones that ran in the last 60 days, then 90 days. Nothing older than 90 days. Report to the owner if this causes problems (for example too few rows). **Order of work for each run (owner, 24 Nov):** (1) first check more shops (all of tier A, then tier B) and take every usable 30-day winner; (2) improve the order-page finder for funnels it missed; (3) only then go to 60 and 90 days. Products with fewer than 5 own ads get fillers from other competitors selling the same or a very similar product (rules 10, 11a), not dropped.
- **5b. Highest reach first (owner, 27 Nov):** the rows of a run are ordered by Ad 1's reach. Row 1 is the product with the highest-reach Ad 1 found, row 2 the second highest, and so on.
- **6.** If Ad 1's funnel page is offline, switch to the competitor with the next-best winning ad for the same product whose Funnelish page still works.
- **7.** Ads don't have to be live; a strong stopped ad still proves the funnel. **An ad taken down by Meta may also be Ad 1, through Adheart** (owner, 23 Nov): Meta's API still gives its dates, reach and countries; Adheart gives its creative and real landing link.

**The other ads in the row**
- **8.** At least 5, at most 6 ads, each with "active since" (days) and reach.
- **9.** Next come the same competitor's other ads for that funnel, highest reach first, each with at least 12,000 reach (minimums changed 28 Nov, see below).
- **10. (changed)** Then, if needed, fillers from other competitors: **first look among the other shops on the competitor list**, then further if needed. The exact same product when the creative is hard to edit, or a very similar product when it is easy to swap in ours; at least 18,000 reach and 800 reach per day (minimums changed 28 Nov, see below).
- **11a.** With fewer than 5 own creatives, fillers only when their product is the same or very similar; otherwise the funnel is dropped.
- **11.** If good fillers are scarce, use more of the same competitor's ads.
- **12.** Order: own ads first, then fillers; most reach first within each group.
- **Ads 2–6 (owner, 28 Nov):** first the same competitor's other ads for the same product, highest reach first; each at least 12,000 reach (no per-day minimum). Only when the competitor doesn't have enough, fillers from other competitors with the same or a very similar product: at least 18,000 reach and at least 800 reach per day. A row that can't reach 5 such ads is dropped.
  From now on, new rows follow this rule. A row with fewer than 5 good ads can no longer be written to the sheet.
- **13.** Look at every ad. No duplicates, no translations.
- **No duplicate creatives (owner, 25 Nov):** the 6 ads of a row must all be different creatives. Ads whose picture or video is the same (also when uploaded again under another ad ID) count as one; only the one with the highest reach stays.
  **Videos (owner, 25 Nov):** video ads are not removed as duplicates automatically (the same cover or hook can hide a different variation). The owner checks videos and rejects duplicates by hand. The automatic duplicate check applies to image ads only.
- **13a.** The ad's angle must fit our funnel (no comparison ads for a non-comparison funnel).
- **13b, 13c.** Video fillers: the same kind of product, working the same way and looking alike.
- **13d.** Image fillers may differ in product, as long as they sell the same result to the same audience.
- **13e.** Search wide before saying fillers are scarce (result and audience words, every market language, the Meta Ad Library, other shops in the row).
- **13f.** Every ad leads to a page that sells a physical product.
- **14, 39.** Every ad fits our funnel's audience.

**The order page**
- **15.** Fully Funnelish preferred; a Shopify order page is fine when Ad 1's advertorial or listicle is Funnelish.
- **16.** Cheapest offer €65 or less (or the same in CHF, GBP or kr). **Competitor price column: the 1-piece price, in local currency and in EUR** (owner, 24 Nov), e.g. "£29.95 ≈ €35.04 (1 pc)"; never a bundle's price per piece. **Price (owner, 27 Nov):** the price of one piece is read from the product's own order page.
- **17.** At most 2 variants (2 colours or 2 sizes, not both). Pack sizes don't count. **Variants (owner, 27 Nov):** products with more than 2 variant options (sizes, colours, models) are out.
- **18.** No quiz funnels.

**The product**
- **19.** Supplements: pills, capsules and supplements for people in at most 10% of rows. Supplements for animals are always allowed and don't count in the 10% (owner, 14 Dec). Drops are allowed and don't count either (owner, 3 Dec). No syrups, food or e-books.
- **20.** No sex products for now (owner, 23 Nov). **Not OK:** sex toys and such (vibrators, other toys, arousal products used during sex) and erection aids. **OK:** intimacy health (pelvic floor, vaginal dryness, menopause, incontinence, prostate) and libido or potency supplements (rule 19's 10% cap on supplements still applies). Judge by the order page, not the advertorial (Comfortis: "relaxation" in the advertorial, a vibrator on the order page). **Breast enlargement products are OK (owner, 27 Nov).**
- **23. (changed, owner 24 Nov)** Products in season: the season is worked out from **the date of the search**. Only two things are out (owner, 24 Nov): **summer products in winter** (December–February; e.g. fans and coolers, tanning, sunscreen, mosquito traps, garden weed killers) and **winter products in summer** (June–August; e.g. heaters, warming products, Christmas gifts). In spring and autumn, and for products without a season, everything is fine. **Lead time 3 weeks** (owner, 24 Nov): a product may come back 3 weeks before its own season comes near again, so summer products are fine again from about 8 February and winter products from about 10 August (ZA: the other way round, summer products from about 10 August, winter products from about 8 February). **For ZA the seasons are the other way round** (summer products out in June–August, winter products out in December–February). **Season (owner, 27 Nov):** judged by the launch date (the search date plus about 3 weeks), not the search date. So summer and garden products are out from about 10 November.
- **24.** Shoes and clothing allowed when fully Funnelish with at most 2 variants.
- **24a. (owner, 2 Dec)** Sleep pillows and seat cushions are out. All neck pillows stay in. Other pillows are allowed.
- **21a. Too branded (owner, 27 Nov):** brands that sell through their own brand shop are out.
- Not offered: Pillowdaddy's neck therapy pillow.

**Used ads and repeats**
- **25.** Never an ad we already used: the three research tabs, ClickUp's "FB/Spy Advertisement Links" field, the ads in "Auto PR" **and the ads in flow C's results tab**.
- **26.** A product may come back in a later run, never twice in one run.

**Links and columns**
- **27. Ad links (owner, 3 Dec):** every ad gets its Adheart link. Only when Adheart doesn't show the creative, the Meta Ad Library link is used. When Meta doesn't show it either, the ad is replaced by another ad, because we wouldn't have the creative. (This replaces the rule of 24 Nov, Meta link first.) The real landing link always comes from Adheart (matched by the Meta ad ID), or the public page when Adheart has no record; never from the display link (owner, 23 Nov).
- **28.** PP link is the order page; ADV/LIS link is the advertorial or listicle (empty if none).
- **29, 38.** Products image link: a real product picture, looked at before adding.
- **30. (changed)** Proven competitor: taken from the competitor list's **"Proven competitor" column**.
- **31.** Approved tick box turns green; dropdowns where possible.

**Relaunch or new**
- **32.** All rows are for CH. A relaunch only when we already tested the product in CH; otherwise "New funnel".
- **33, 33a, 33b.** A relaunch is the same product in a similar funnel; prove it by comparing funnels and product pictures. **Relaunch or new (owner, 27 Nov):** A new advertorial with a different angle, or a different product with a similar name, is a new funnel.
- **34.** Hold back only when the exact same product is "launched" or "ready for launch" in that market ("launched" gets a warning instead, until we can read the ad accounts).
- **34a. Already tested with the same ads (owner, 27 Nov):** a relaunch is out when its ads are the ones we already used in CH (same picture or video, also in another language).
- **40.** SKU only for a real relaunch.
- **Kind is only "Relaunch" or "New funnel"** (owner, 24 Nov; never "Possible relaunch"). Find relaunches through the **competitor links saved on the ClickUp cards** (ADV/PP of the card contain this funnel or the same competitor's product), not only by product name; then compare pictures side by side (rule 33a). Example: Velodent = CHP261 SnapSmile, copied from lutanova.com/de/Velodent. Proven relaunch → SKU; otherwise "New funnel" and the similar SKU in the Match note. Until the ad accounts can be read, ask the owner which "launched" matches are really active (24 Nov: only BHP959).

**Run size and special cases**
- **35.** Test phase: at least 8, at most 10–12 rows per run.
- **36.** Gadget shops (kaufjoy and similar): Ad 1 at least 40 days; 1-piece offer about €17 or more.
- **37, 37a.** The same product from the same competitor in other markets is one row; German ads preferred.
- **41. (owner, 26 Nov)** Branded competitors whose video ads are hard to edit (for example the German health magazines and Morge): only take their German-language ads, so the videos can be copied as they are.
- **42. (owner, 2 Dec)** Videos: German videos come first. Videos in other languages only when they are short: about 150 seconds at most.
- **43. (owner, 2 Dec)** Hard-to-edit videos: when a competitor's videos are long videos in a language other than German, take their best picture ads instead.
- **44. Write with a warning instead of holding back (owner, 3 Dec):** when a row only lacks something I can't check (page doesn't load, price unreadable, product form unclear), I write it with the open point in Match note. Hard rule failures (supplement limit, too branded, ads already used, under 5 ads) stay out.
- **44a. When the competitor's funnel is no longer available (owner, 3 Dec):** only write the row when it's a relaunch of a product we already ran in CH with our own funnel, and our funnel still loads. Our funnel links go in the Match note. A new funnel whose competitor page is offline is not written, because we can't copy it.
- **45. Count all the ads before saying "too few" (owner, 3 Dec):** before I drop a product for too few ads, I pull all of that competitor's ads with at least 12,000 reach from GetHookd, Adheart and AdTruffle.
- **46. Use the fast sources first (owner, 3 Dec):** I use GetHookd, Adheart and AdTruffle first, and Meta only when none of them has a reach number. I don't wait while Meta is at its usage limit.
- **47. (owner, 14 Dec)** Only products with the Health Routine logo count as too branded.
- **48. (owner, 14 Dec)** Speed-camera detectors are OK.
- **49. (owner, 14 Dec)** A product already in the sheet is OK when its ads are different.
- **50. (owner, 14 Dec)** Meta: pause only from 95%, for 1 minute.

## 8. Build steps

1. **Receiver:** new version of `comp_receiver.gs` (results tab, activity log, automatic colour). The owner publishes it.
2. **Flow B additions:** "Added on" and "Tier" columns in the competitor list, filled for all rows; flow B keeps them up to date.
3. **Page picker:** reads list and log, picks the due pages in tier order.
4. **Ad puller:** builds on `product_research/meta_search.py` (GB included since 23 Nov).
5. **Ad checker:** availability, creative and landing link on the public Ad Library page (builds on `competitor_list/meta_status.py` and `meta_pages_check.py`); Adheart when needed (`competitor_list/adheart.py`).
6. **Funnel checker:** Funnelish proof, price, variants, picture.
7. **Judged step** (Claude, following section 7): product rules, used ads, relaunch or new, fillers, row building.
8. **Writer and summary:** rows and log written as they are done; a short summary at the end.
9. **Test run:** tier A pages first, stops at 10 rows; the rows are shown to the owner before any further run.

A schedule and Slack messages come only when the owner decides.

## 9. Answers to the open questions (owner, 23 Nov)

1. **Name:** flow C is "Ad Library Research"; tabs "Ad Library Research" (same layout as "Auto PR") and "Activity log".
2. **"Added on" for existing rows:** their "Checked on" date.
3. **Tiers:** a new first tier for shops that are Funnelish confirmed, proven and active (now A to D, section 4).
4. **Run limit:** the test run stops at 10 rows.
5. **Order inside a tier, shared pages, pages with no ads** (23 Nov): see section 5, step 2.

## 10. Still waiting for

- Nothing: the owner approved this plan on 23 Nov. Building starts in the order of section 8.
