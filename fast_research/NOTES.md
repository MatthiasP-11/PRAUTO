# Fast research (experiment, not yet approved)

A rebuild of flow C's research part, made to be faster. **Not part of PRAUTO yet.** It lives only on the branch
`claude/blissful-bohr-2cm3v9`, never on `main`. The owner decides after seeing the results whether it becomes a flow.
Until then nothing from here goes into `CLAUDE.md`, `PLAN.md` or the sheet's rules.

## Why (chat with the owner, 3 Dec)

Flow C today is slow because it goes shop by shop, asks Meta page by page (often at 85–88% of Meta's limit),
does the expensive checks (funnel pages, links) before the cheap ones (used ads, ClickUp, supplements, price), counts
ads late, keeps its memory only in `data/` (lost when the cloud computer is wiped) and has its rules spread over 7 scripts.

GetHookd and AdTruffle subscriptions are stopped (owner, 3 Dec). Sources left: **Adheart** (finds ads; no reach
numbers) and the **Meta Ad Library API** (the only source of reach).

## Plan

1. Adheart finds which competitor Facebook pages run ads and which ads are new (search by page, not by shop).
2. Meta gives the reach of all ads of those pages, 10 pages per question.
3. A memory file keeps every reach number; the next day only new and running ads are asked again.
4. Ads grouped by product; cheap checks first (used ads, ClickUp, product rules), ad count, then funnel page, then pictures and links.
5. Claude judges only the short list. Browser steps on the owner's Mac. Schedule only when the owner decides.

## Progress

### 3 Dec: test "do Adheart's free signals find the big ads?" (`test_1203/`)
- Adheart pool: 182,020 ads since 1 June linking to the 60 competitor shops behind the "Ad Library Research" rows
  (14 min; 16 of 42 parts hit the 6,000 cap). 288 of the sheet's 431 ad IDs were in it.
- Meta truth: 40 test pages (random, among pages holding sheet ads, at most 700 Adheart ads each):
  23,606 ads with reach in **257 s, 242 questions, usage 62% → 68%**. 638 ads ≥12k.
- Result (`results.txt`): days running and copies do **not** pick the big ads well. Days ≥7 keeps a third of the
  ads but loses 19% of the ≥12k ads; the page's top ad was in its top 5 by the signal for only 9 of 37 pages.
  → No ranking by Adheart signals.
- Adheart knows 29 of 30 "missing" big ads; they link to the competitor's other shops (sernalique.com,
  plutovisa.com). → Search Adheart by page, not by shop.
- Meta asked 10 pages at a time is fast. The old slowness came mostly from page-by-page questions at high usage.
- Owner's question: is a test at today's Meta level representative? Quality yes (reach numbers are the same);
  speed no (today was a quiet day). Log Meta's % at every step and repeat a timing run at a busy moment.

### 3 Dec: owner said "build the test version"
- Next: build the pipeline in `fast_research/`, run it, compare its rows with the current "Ad Library Research" rows.
- Rebuilt after the wipe (12:12): ClickUp catalogue (`product_research/catalogue.py`, 2,170 cards) and the used-ad record
  (receiver `used_ads`, saved in `data/fast/used_ads_raw.json`). Both are rebuilt by those two commands in a new session.
- Code written: `common.py` (memory + step log), `step1_pages.py` (pages from the competitor list by tier),
  `step2_reach.py` (Meta, 10 pages per question, memory), `step3_links.py` (Adheart by ad ID: link, creative group,
  video length; **Adheart only finds older ads by ID when a date range is given**), `step4_products.py` (group by
  product, cheap checks, short list). Memory copy: `fast_research/memory/memory.json.gz`. Timings: `runs.md`.
- Tier A: 1,744 pages from 180 shops (tiers A–C: 3,911 pages). Step 2 started 12:18, about 30 pages per 2 minutes.

## How to continue in a new session
1. `cd` to the repo root, check out this branch.
2. `python3 product_research/catalogue.py` (ClickUp) and the receiver's `used_ads` call (see step 4) if `data/` is gone.
3. `python3 fast_research/step1_pages.py --tiers A`, then step2, step3, step4 (the memory copy is reloaded automatically).
- 12:28 the cloud computer restarted; step 2 was restarted where it stopped (nothing lost: memory saved after each batch).
- **14:29 Meta's limit is the real ceiling:** in 2 hours only 400 of 1,744 tier A pages; usage rose 62% → 85% from our
  own questions (pauses of 5 minutes). 65,580 ads seen for 210 pages, only 1 in 20 with ≥5,000 reach: we pay for
  thousands of small ads. Change: lighter questions (no per-country breakdown, 1,000 ads per question instead of 200).
  Cost: UK-only reach missing (eu_total_reach leaves the UK out); add it later for the short list only.
- Also learned: steps 2 and 3 must not run at the same time (both write the memory file).

### 3–4 Dec: first full run on tier A
- Step 1: 1,744 pages from 180 tier A shops (2 min). Step 2: finished 18:47 on 3 Dec; the last 1,314 pages took
  **58 min, 466 Meta questions, highest 83%, no pauses** (with the light questions). 248,713 ads seen, 12,425 kept (≥5,000).
  The cloud computer restarted twice during step 2 (12:28 and later); each time step 2 went on where it stopped.
  Meta was at 64% after 3 hours without our questions: other users do share the limit. What runs out is
  "total time" (Meta's answer time), not the number of questions.
- Step 3: 17 s, Adheart knows 5,457 of 6,109 ads ≥12k. Step 4: 6 s, 772 products, **short list 100** (92 not in the tab).
  Dropped: no Adheart link 682 ads, no Ad 1 516, under 5 ads 121, all ads used 19, no product name 16. See `shortlist.md`.
- **Comparison with the 79 rows in "Ad Library Research":** only 22 Ad 1s are in the new memory. The 57 missing:
  33 pages not in the tier A page list (24 rows come from tier B, 7 from D, 3 not in the list, and some tier A shops'
  pages are missing from the competitor list), **17 UK-only ads (no UK reach since the light questions)**,
  3 older than 150 days, 3 other, 1 unknown to Adheart.
- Problems seen in the short list: products named by the article address (one product under several names, e.g.
  Myko on programgenetycy.pl), competitor groups too wide ("Other stores" chains join unrelated shops, e.g. it.com
  with SaaS ads), the competitor shown is the group's first shop, not the funnel's shop.
- Next fixes: (1) Adheart finds the pages that advertise for the shops now (the competitor list's page IDs are
  incomplete); (2) UK reach only for pages that run UK ads; (3) show the funnel's own shop; merge one product's
  article names; (4) then judge the top of the short list by hand and compare with the current rows.

### 4 Dec: fix 1 run stopped, fix 3
- Fix 1's Adheart page search found 5,050 more pages. Step 2 on them was stopped by the owner at 2,610 of 5,050
  (14:55): these pages run huge numbers of ads (476,429 seen), Meta stayed at 85% and paused 17 times, ~100 pages per 30 min.
  Many are big pages that are not competitors, reached through the "other stores" chains (gyms, Meta, price sites).
- Step 3: 71 s, Adheart knows 11,488 of 13,961 ads ≥12k. Step 4 without a filter: 379 on the short list, the top full of non-competitors.
- **Fix 3 (step 4):** only funnels on shops of the competitor list and not in `not_competitors.txt` (69 of the 73 sheet rows
  with a link pass); the row's shop is the funnel's own shop; article names on one shop are joined when their ads share a
  creative group or headline (453 names joined); flag "shop not Funnelish". Result: 430 products, **short list 88** (85 new).
- Sheet comparison: still 22 of 79 Ad 1s in memory. Of the 57 missing: 33 pages not in the tier A list (rows from tiers B/D),
  23 pages asked but the ad missing (**17 UK-only**, 3 older, 3 other), 1 unknown to Adheart. The 33 extra pages from
  fix 1 did not add sheet Ad 1s. → Step 2b (UK) started 15:0x, only for shops in the competitor list.
- Next: step 2b's result, page filter for Adheart's discovered pages (keep a page only if most of its ads go to listed shops),
  then judge the top of the short list by hand.

### 4 Dec evening: UK step (2b)
- Adheart: 779 pages with UK ads (listed shops only). Meta with the per-country breakdown: about 3 min per 10 pages,
  then stuck from 20:28 at 85% usage (one group of pages with very many UK ads); the cloud computer restarted at
  ~15:05 and again at ~23:14, each time stopping the step. Saved: 2,340 ads new or raised through UK reach.
- 4 of the 17 UK-only sheet Ad 1s found (26 of 79 in total). Short list rebuilt 23:15: **92 rows** (86 new), 6 with a UK-raised Ad 1.
- Lesson: UK reach with the breakdown is too heavy for whole pages. Next version: ask only the short list's ads (or the
  ≥12k ads Adheart shows in GB) by ad ID, and let step 2b remember which pages are done, so a restart goes on.

### 5 Dec: hand check of the short list
- Bug found: Meta's taken-down ads all carry the same text ("…not following our Advertising Standards"), so joining
  article names by headline merged different products on one shop. Fixed (that text is ignored). Short list: 111.
- Step 5 (`step5_funnels.py`, uses flow C's funnel checker): 111 funnels in 6 min; 95 online, 92 Funnelish, 91 order pages.
- Step 6 (`step6_judge.py`): hard checks → 73 left; read by Claude → **9 good rows** (`check_1205.md`).
- Lessons: (1) the German health magazines' big ads are mostly capsule sets (supplement cap); (2) many "new" products
  are products already in the tab under another name or shop (veneers, mullein pen): step 4 should compare product
  names from the order page, not only the link; (3) sex toys / erection aids and season can be checked from page text.

### 5 Dec: flow named, rows written
- Owner named it **Flow E: Faster Research**. Owner chose a last column "Found by" in "Ad Library Research" instead of a
  new tab; `comp_receiver.gs` version 11 published by the owner 5 Dec (new column, drop-down Flow C / Flow E).
- With the owner's OK: all 79 existing rows got "Flow C" (`fill_found_by.py`; read back: no other cell changed).
- 9 rows written, run E-2026-12-05-1, **sheet rows 81–89** (`step7_write.py`, rows built from `check_1205.md`).
  Row 85 Relivra has no product picture (none on the funnel pages; Adheart previews refuse direct download).

### 5 Dec: owner's feedback on rows 81-89
- 81, 86, 87 too branded (German health magazines, brand "Health Routine"); 88 not enough potential; 84 skip (owner saw
  12k for Ad 1; Meta says 67,686, of which 67,164 NL: asked the owner where they saw 12k).
- Duplicate pictures in 82, 83, 85, 89: step 4 only used Adheart's creative group. New `dedupe_rows.py` uses picture
  fingerprints (flow C's `creatives.py`, rule 13). Fixed: row 83 (3 duplicates replaced by other HemRelief ads), row 89
  (ad 5 removed: same video cover as ad 1, owner's call; 5 ads left). Rows 82 (3 different ads) and 85 (4) can't reach
  5 different ads: to be deleted (owner's OK; the receiver won't delete rows with Feedback).
- Row 85: the PP link was the advertorial (/sp page); the funnel checker didn't click through.
- To build in: picture fingerprints in step 4 (before the short list); health-magazine shops as too branded (owner to OK).
- Owner 5 Dec: rule added: "Health Routine" health-magazine shops are too branded (`too_branded.txt`; step 5 also
  looks for the brand in the page code; step 6 puts them out: 18 short-list rows). Rows 82 and 85: owner said delete;
  the receiver keeps rows with Feedback, so the owner deletes them by hand.

## Run E-2026-12-05-2 (5 Dec, owner asked for 6 more rows)
- Tiers A+B: 1,304 tier B pages in 22 min (596 Meta questions). Short list 223, after picture check 197, funnels online 164, to judge 99.
- Written: rows 88-91 (SynKlar, DiabeFit, Nervpulsa, Negléra CHP422). QuitRitual (altheavive.com) dropped at the end: its ads repeat. DiabeFit: one ad removed (same picture in German and French).
- Only 4 of 6 found. Main reasons for the rest: capsules, erection products, same product as rows already in the tab, own brand shops, order page not available, price over €65, relaunch not run in CH.

## Owner feedback 7 Dec on rows 81-91
- Approved: 82 HemRelief (owner deleted ad 6), 87 Respirae, 90 Nervpulsa, 91 Negléra.
- Too branded: 81, 84, 85 (all Health Routine shops, written before that rule; the rule now keeps them out).
- Not enough potential: 83 Repelix, 86 Affinera.
- 88 SynKlar: ads 3-6 too weak (255-573 reach a day over 60-90 days). Approved rows 90/91 have ads of about 470-3,100 a day.
- 89 DiabeFit: the owner rejected this product before (row 9 DiabeCheck: "can't run this specific product"). Lesson: step 6 must also check rows the owner rejected by feedback, not only the same name.

## 8 Dec: page filter and Meta cost test (owner asked: top ads only, 5-day cut, page filter first)
- Meta can't be asked for single ads: the Ad Library API can't sort by reach and has no minimum reach; asking an ad by
  its ID is refused ("does not support this operation") and the multi-ID lookup is switched off. So a 5-day cut can't
  make Meta send fewer ads; it can only be applied after Meta's answer (no saving).
- `page_filter.py`: Adheart's 100 newest ads (60 days) per page; keep the page when at least half of the ads with a
  link go to shops of the competitor list (not in not_competitors.txt). Remembered 14 days. step 2 skips dropped pages.
  Run on tiers A+B: 12,896 pages (step 1 found 9,846 through Adheart), 69 min, **kept 3,583 (28%)**.
- Check with the memory (no Meta questions): of 14,439 ads >= 12k to listed shops, 13,972 kept (97%); of 15,803 other
  ads >= 12k, 13,440 dropped (85%). All 154 ads of approved rows are on kept pages; only rejected row 64 (Hello Intima) is dropped.
- Meta test (`test_1208/`, 20 kept + 20 dropped random pages, one page per question): kept 93 s answer time, 45,614 ads;
  dropped 11 s, 1,978 ads. 79 s of the kept pages' time were 2 Kickstarter project pages: **kickstarter.com is on the
  competitor list** (tier D, "Probably Funnelish"), so 90 heavy pages pass the filter through it. Without them: kept
  18 pages 14 s, 1,656 ads, 27 useful ads (restfulness.co). The dropped pages' "useful" ads were all Kickstarter or Revopoint: 0 real loss.
- 5-day cut: 0 of the 57 useful ads on kept pages ran under 5 days (Meta's dates). A page-level cut (skip pages whose
  newest ads are all under 5 days) would drop pages with good ads (newest ads are always young): not used.
- Ask the owner: add kickstarter.com to `ad_library_research/not_competitors.txt`.

### 9 Dec: kickstarter.com removed (owner: "fully removed, it's irrelevant")
- Row 1128 kickstarter.com deleted from "Funnelish Competitors" (no owner notes; copy in `competitor_list/removed_2026-12-09.jsonl`;
  read back: 2,315 shops, no kickstarter row). Added to `competitor_list/not_listed.jsonl` and `ad_library_research/not_competitors.txt`.
- Page filter: `--recheck-shop kickstarter.com` asked Adheart again for the 242 pages that counted it (96 s): **kept 3,391 of 12,896**
  (was 3,583); 0 Kickstarter pages kept.
- Still mentioned: row 845 gesundimaltermagazin.de lists kickstarter.com under "Other stores" (asked the owner before changing it).

## Run E-2026-12-09-1 (9 Dec, owner asked for 10 rows): 9 rows written, sheet rows 92-100
- New checks first (owner's yes, 9 Dec): ads 2-6 at least 470 reach a day (step 4 and 4b; row 88 SynKlar); products like rows the owner
  rejected are marked for comparison (step 6; row 89 DiabeFit = row 9 DiabeCheck); step 4b also skips ads already in tab rows.
- Tiers A+B with the page filter: Meta step 3,391 pages in 26 min, highest usage 24% (one page group gave Meta error 500 every
  time; step 2 now asks such a group page by page and skips a page that still fails). Short list 199 -> 180 after pictures.
- Tiers C+D added (10,069 pages from the competitor list, no Adheart page search): filter kept most of them (pages Adheart shows
  no ads for are kept). Step 2 stopped at 3,810 of 7,849 pages: trysoviren.com (a shop on the list with many pages and huge
  numbers of ads) pushed Meta to 85%. Short list 335 -> 281 after pictures; 103 new funnels opened.
- Rows (Ad 1 reach): 92 neck therapy pillow pillowdaddy.de (1.32M; same product as row 58, rejected under the old pillow rule),
  93 skin tightening cream olavita.co (no product picture), 94 Rootera shampoo curavel.dk (price not read), 95 Öronfrid tinnitus
  oil healzura.com, 96 LensVea glasses solovea.com, 97 EcoHeat heater curalishealth.com, 98 HudLugn skin-fold cream lorvado.com,
  99 Lensora glasses elenoura.com (same glasses as 96), 100 WrinkleEase bee venom roll-on levenoras.com.
- Why not 10: most tier C/D candidates are general dropshipping shops with offline pages and false relaunch matches; the rest were
  supplements, erection products, brand shops (Koprez, Celeysa, Laipan, cupids), products already in the tab, garden products
  (weed killers, out from November) or prices over €65.
- To do: trysoviren.com-type shops (many pages, thousands of ads) should be left out of the Meta step; the C/D page filter keeps
  pages with no Adheart ads, which makes the C/D step big.

## 9 Dec: 80 shops with huge ad volumes removed (owner's OK)

Groups 1 and 2 of `competitor_list/heavy_shops_proposal_2026-12-09.md` (52 big stores, brands, link sites, dating and
ticket sites; 28 general gadget shops such as trysoviren.com) were deleted from "Funnelish Competitors" (2,315 → 2,235
rows, copies in `competitor_list/removed_2026-12-09.jsonl`), added to `not_listed.jsonl` and
`ad_library_research/not_competitors.txt`. Group 3 (27 shops) stays. The page filter rechecked the 1,100 pages that
counted these shops: 790 were kept before, 23 now (of the pages with 100+ ads: 429 before, 17 now). In all the filter
now keeps 10,473 of 21,935 pages (was 11,240). `--recheck-shop` takes several domains, comma-separated.

## Run E-2026-12-09-2 (9 Dec, owner asked for 10 more rows; "fast sources first, Meta only if they don't do the job")
- Feedback on rows 92-100: 94, 95, 97, 98 approved; 92 too expensive (€59.99), 93 summer product, 96/99 self-adjusting
  glasses skipped (with row 88: 3 times), 100 already tested with the same ads.
- Start 18:05. Meta was at 85% from the first question: stopped. GetHookd (Funnelish shops, our countries, >= 12k reach):
  1,626 ads, 641 new to the memory (`add_gethookd.py`), Adheart knew 555. Steps 4-6 in 2 minutes; 115 to judge.
- **Rows 101-105 written 18:21** (16 min): BackFlex/Orthogürtel CHP842 (918k, 'too aggressive now', competitor offline,
  our CH funnel loads), SwellCalm CHP749 (kinzeno.com), ThroatCalm CHP359 drops (rubelena.com offline, our funnel loads),
  NeuroNeck Pro (curalishealth.com, new), WattSaver (vevaro.nl, new). Pictures from our CH funnels for the relaunches.
- Left out: LashGlam CHP1172 (4 of its ads are already our used ads, rule 34a), LashVive CHP1190 ('ready for launch'),
  step 4 grouped different products of one shop (orthotal knee/foot bandages, kinzeno roller/hip): fixed by hand.
- AdTruffle's API needs the Growth plan (refused). Meta step restarted for the last 5 rows (3,451 pages left).
