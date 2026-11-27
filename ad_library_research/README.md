# Flow C: Ad Library Research

Finds winning products by pulling the ads of the shops on the competitor list (flow B's "Funnelish Competitors" tab) from the Meta Ad Library, checking them against the owner's rules and writing rows for approval. Flow C only **reads** the competitor list; it writes only its own two tabs. The full plan, approved by the owner on 23 Nov 2026, is [`PLAN.md`](PLAN.md).

## Build progress (plan section 8)

| Step | What | State |
|---|---|---|
| 1 | Receiver: `competitor_list/comp_receiver.gs` version 3 (results tab, activity log, colour for new shops) | Done: published by the owner on 23 Nov; both tabs created (empty). |
| 2 | Flow B: "Added on" and "Tier" columns (`competitor_list/tier.py`, `fill_added_tier.py`, hooks in `bulk_competitors.py` and `run_chain.sh`) | Done 23 Nov with the owner's go: "Added on" (column C) and "Tier" (column G) filled for all 1,907 rows; tiers A 153, B 233, C 189, D 1,332. |
| 3 | Page picker (`pick_pages.py`, reads only) | Done 23 Nov. Dry run: 572 shops due, 5,665 pages (A 151 shops / 1,440 pages, B 232 / 2,908, C 189 / 1,317); D waits (1,330 shops). First: lavira-shop.com, solblom.com, lutanova.com. 5 shops have no page ID: calira-shop.com, ausevia.com (A), kliewe.de (B), elverrashop.com, shoplenura.com (D). |
| 4 | Ad puller (`pull_ads.py`, builds on `product_research/meta_search.py`; writes only to `data/`) | Done 23 Nov. Test on the first 6 tier A shops: 137 pages, 31,165 ads, 171 s, Meta usage at most 8%. 184 Ad 1 candidates, but **152 of them were taken down by Meta** (no creative, no address) and none is running now; 32 usable, 24 with a known shop. 56% of all ads pulled were taken down. 1,211 ads run now, 665 of them started in November (too young for Ad 1 yet). |
| 5 | Ad checker (`check_ads.py`; real landing link from Adheart by Meta ad ID, public page as fallback) | Done 23 Nov. Test on the 184 candidates of the first 6 shops: 147 kept (landing link from Adheart for all 147; row link Meta 31, Adheart 116), 35 dropped (taken down and not in Adheart), 2 without a landing link. The real landing showed another shop than the puller's guess for 60 ads. 54 funnels on 8 shops (7 tier A: ceravix.com 49 ads, lavira-shop.com 42, elenovaluxury.com 31, lutanova.com 15, veloruna.com, zelevoria.com, balomela.com; fioraluna.com tier D). Adheart link for the row: `https://adheart.me/en/ads/s_<Meta ad ID>` (owner tested 23 Nov: it opens exactly that ad; the s_ number in Adheart's picture address is an older copy of the same creative with other dates and reach). |
| 6 | Funnel checker (`check_funnels.py`: Funnelish proof, online, advertorial → order page by clicking, prices, cheapest, variants, quiz, picture) | Done 23 Nov. Test on the 54 funnels: 53 Funnelish (fioraluna.com/DermaBalance not), 43 online, 10 show Funnelish's error page (offline), no bot checks, no quiz; order page found for 42 of the 43 online. Fixed on the way: Funnelish pages load pictures from Shopify's servers (not a Shopify page); prices written "39,95€"; advertorials that mention prices are clicked through. The share picture (og:image) is sometimes a flag: the judged step looks at every picture (rule 29). |
| 7 | Judged step: `build_candidates.py` (mechanical: groups ads into products, Ad 1, own ads, used-ad check, ClickUp hints) + Claude's judgement in the session for the test run | Done 23 Nov for test run C-2026-11-23-1: 37 products with a valid Ad 1 from 6 shops; 10 chosen (see CLAUDE.md). Product pictures: the order page's share picture is useless (flags, icons); the first large gallery photos are collected and looked at by eye (rule 29). |
| 8 | Writer (`write_rows.py`, dry run by default; rows by Row key, log lines by Run ID + page ID) | Done 23 Nov. |
| 8a | Product picture (`product_image.py`): every picture of the advertorial and order page, logos/badges/flags/icons left out, ranked (product name, plain background, place on the page); one contact sheet per row to check by eye; `--pick` saves the choice. `write_rows.py` refuses rows whose picture wasn't checked (owner, 27 Nov: the old pictures were often logos, people or before/after shots). `check_funnels.py` uses the same ranking for its first choice. | Done 27 Nov. |
| 9 | Test run (tier A first, stops at 10 rows) | Done 23 Nov: run C-2026-11-23-1, 10 rows + 137 log lines written with the owner's go (first 6 tier A shops). Waiting for the owner's review. |

## Sheet tabs (competitor spreadsheet, receiver `comp_receiver.gs`)

- **"Ad Library Research"**: the results, same columns as the "Auto PR" tab plus **Tier** (after "Proven competitor"). Tick box turns green, dropdowns for Kind, Market(s), Category, Proven competitor, Tier, Original country. Rows are added by Row key; a resend skips rows already there.
- **"Activity log"**: one line per Facebook page checked: Run ID, Date, Shop domain, Facebook page ID, Tier, Ads pulled, Ad 1 candidates, Rows written, Result note, Next check due. A line with the same Run ID and page ID is never added twice.

Receiver steps for flow C: `alr_setup` (creates both tabs right of "Funnelish Competitors"; safe to call again), `alr_rows`, `alr_append`, `alr_set_ads`, `alr_set_fields`, `log_append`. `competitor_list/rx.py` sends them.

## Yield (24 Nov, 26 tier A shops; products with an unused Ad 1 on a Funnelish funnel that loads, before product rules)

| Ad 1 rule | ran last 30 d | ran last 60 d | started last 30 d |
|---|---|---|---|
| 8 days, 20,000 reach, 1,000/day (owner keeps this) | 21 | 39 | 4 |
| 7 days, 15,000, 1,000/day | 27 | 51 | 9 |
| 5 days, 10,000, 1,000/day | 43 | 74 | 20 |

Owner (24 Nov): keep the Ad 1 rule; recent winners first (ran in last 30 days, then 60, then 90, nothing older). Run C-2026-11-24-1 (60 more tier A shops): 137 products with an Ad 1 (58 at 30 d, 34 at 60 d, 45 at 90 d); 20 rows chosen.

## Notes for the next steps

- Ads taken down by Meta (text replaced by "This ad was run by an account or Page we later disabled") are marked `removed_by_meta`. Owner to decide whether they may be Ad 1 (only through Adheart, rule 27).
- **Real landing link: always from Adheart (owner, 23 Nov: "don't assume").** `competitor_list/adheart.py` `page_ads(page_id)` returns each ad with `metaAdId` (= the Meta ad ID), `funnel.link.caption` (the display link) and `funnel.link.uri` (the real landing page). Match by `metaAdId`. Example 23 Nov: display link smartpower-uk.com → lavira-shop.com/op, eyes-uk.com → zelevoria.com/vsp/art, calmskin.uk → fioraluna.com/DermaBalance. For the 152 taken-down candidates of the first 6 shops, Adheart had the landing link and creative of 116. Only when Adheart has no record: the public Ad Library page (`competitor_list/resolve_ads.py`); never the display link.
- Taken-down ads on the public page (checked 23 Nov) show "Inactive", the dates, the page name and only "This content was removed because it didn't follow our Advertising Standards" or "This ad was run by an account or Page we later disabled ...": no creative, no link.
- **Advertorials often show prices (owner, 23 Nov: that's normal).** A price on a page doesn't make it the order page; `check_funnels.py` clicks through pages whose address marks them as an article or advertorial (adv, art, article, advertorial, blog, listicle, pre) to reach the real order page.
- **Sex vs intimacy (owner, 23 Nov: intimacy may be OK, sex products not for now):** read the order page, not the advertorial. Example: Comfortis (ceravix.com, lutanova.com) is sold as relaxation and intimacy in the advertorial, but the order page calls it a vibrator ("vibromasseur") → sex product, dropped. Owner's line (23 Nov): sex toys and erection aids not OK for now; intimacy health and potency supplements OK (PLAN.md rule 20).
- Headless browser: `pip install playwright` (Python package only), then launch with `executable_path="/opt/pw-browsers/chromium"`; never `playwright install`.
- Meta's API only gives the **display link** of an ad (typed freely by the advertiser), not the landing page. It is often invented: on lavira-shop.com's pages smartpower-uk.com, eyes-uk.com, fuel-uk.com, skin-uk.com and calmskin.uk do not exist, energy-uk.com is an empty page (checked 23 Nov, owner spotted it). The puller's shop is a first guess; step 5 takes the real landing link (public Ad Library page or Adheart) and sorts again.

- The headless browser is needed for steps 5 and 6. Chromium is in the cloud computer (`/opt/pw-browsers/chromium`), but the Python package `playwright` is not installed in a fresh session; `competitor_list/meta_status.py` imports it.
