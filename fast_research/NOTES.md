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
