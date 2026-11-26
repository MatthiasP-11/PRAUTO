"""Flow C, build step 5: checks the Ad 1 candidates of a run (PLAN.md section 5, steps 5 and 10).

For every candidate the puller found (data/ad_library/<run id>/ads.jsonl), and optionally the filler ads too:
  - Real landing link: ALWAYS from Adheart first (owner, 23 Nov: "don't assume"). competitor_list/adheart.py
    page_ads(page) gives each ad with metaAdId (the Meta ad ID), funnel.link.caption (the display link, which is
    often invented) and funnel.link.uri (the real landing page). Only when Adheart has no record of the ad, the
    landing link is read from the ad's public Ad Library page in a headless browser. The display link is never used.
  - Shop: the domain of the real landing link (may differ from the shop the puller guessed).
  - Available on Meta: not taken down (owner, 24 Nov: active and inactive ads both get the Meta link). Whether the
    public page says "Ad isn't in the Ad Library" is checked afterwards by verify_links.py, which opens the pages.
  - Link for the row (rule 27): the Meta Ad Library link when available; otherwise Adheart (owner, 23 Nov: a
    taken-down ad may be Ad 1 through Adheart). A taken-down ad Adheart doesn't know has no link and is dropped.
  - Creative: Adheart's picture/video preview and format, when Adheart has it.

Writes data/ad_library/<run id>/checked.jsonl (one line per checked ad) and prints a summary. Writes nothing to the
sheet. Run from the repo root:
    python3 ad_library_research/check_ads.py --run-id C-2026-11-24-1 [--fillers]
"""
import asyncio, json, re, sys, urllib.parse
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list")]
from adheart import page_ads                           # noqa: E402
from pull_ads import root                              # noqa: E402

CHROMIUM = "/opt/pw-browsers/chromium"
ADHEART_AD = "https://adheart.me/en/ads/s_"
NOT_A_SHOP = {"facebook.com", "fb.com", "google.com", "instagram.com", "fb.me", "m.me", "whatsapp.com", ""}


def adheart_index(page_ids, workers=6):
    """{meta ad id: adheart record} for these pages (Adheart's own cache in data/competitors/adheart/).
    Six pages at a time (Adheart's 429 answers are waited out in adheart.py)."""
    from concurrent.futures import ThreadPoolExecutor
    idx = {}

    def one(p):
        try:
            return page_ads(p)
        except Exception as e:                         # one page failing must not stop the run
            print(f"  Adheart page {p}: {str(e)[:100]}", flush=True)
            return []
    with ThreadPoolExecutor(workers) as ex:
        for i, ads in enumerate(ex.map(one, sorted(page_ids)), 1):
            for a in ads:
                if a.get("metaAdId"):
                    idx[str(a["metaAdId"])] = a
            if i % 10 == 0:
                print(f"  Adheart: {i}/{len(page_ids)} pages, {len(idx):,} ads known", flush=True)
    return idx


async def public_landings(ids):
    """{ad id: [landing links]} read from the ads' public Ad Library pages (only for ads Adheart doesn't know)."""
    from playwright.async_api import async_playwright
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROMIUM)
        ctx = await b.new_context(locale="en-GB")
        sem = asyncio.Semaphore(3)

        async def one(i):
            async with sem:
                pg = await ctx.new_page()
                try:
                    await pg.goto(f"https://www.facebook.com/ads/library/?id={i}", wait_until="domcontentloaded", timeout=60000)
                    try:
                        await pg.wait_for_selector("div[role=dialog]", timeout=15000)
                    except Exception:
                        pass
                    await pg.wait_for_timeout(2500)
                    links = await pg.eval_on_selector_all("div[role=dialog] a", "els=>els.map(e=>e.href)")
                    got = []
                    for l in links:
                        if "l.facebook.com/l.php" in l:
                            u = urllib.parse.parse_qs(urllib.parse.urlparse(l).query).get("u", [""])[0]
                            if u and u not in got:
                                got.append(u)
                    out[i] = got
                except Exception as e:
                    out[i] = []
                    print(f"  public page {i}: {str(e)[:80]}", flush=True)
                finally:
                    await pg.close()
        await asyncio.gather(*(one(i) for i in ids))
        await b.close()
    return out


def main():
    a = sys.argv[1:]
    run_id = a[a.index("--run-id") + 1] if "--run-id" in a else sys.exit(__doc__)
    d = ROOT / "data" / "ad_library" / run_id
    ads = [json.loads(l) for l in open(d / "ads.jsonl")]
    todo = ads if "--fillers" in a else [x for x in ads if x["candidate"]]
    print(f"{run_id}: {len(todo)} ads to check", flush=True)
    idx = adheart_index({x["page_id"] for x in todo})
    missing = [x["ad_id"] for x in todo if x["ad_id"] not in idx and not x["removed_by_meta"]]
    # --adheart-only: skip opening public Meta pages (slow for big runs, and Facebook often holds the cloud back)
    print(f"  {len(missing):,} ads not in Adheart", flush=True)
    pub = asyncio.run(public_landings(missing)) if missing and "--adheart-only" not in a else {}
    out, why = [], Counter()
    for x in todo:
        h = idx.get(x["ad_id"])
        link = ((h or {}).get("funnel") or {}).get("link") or {}
        landing, source = (link.get("uri") or "").strip(), "adheart"
        if not landing and x["ad_id"] in pub and pub[x["ad_id"]]:
            landing, source = pub[x["ad_id"]][0], "meta page"
        shop = root(landing)
        # owner, 24 Nov (rule 27): Meta link for active AND inactive ads; Adheart only when taken down ("later disabled")
        # or when the public page says "Ad isn't in the Ad Library" (verify_links.py opens the pages for that)
        available = not x["removed_by_meta"]
        if available:
            row_link, link_source = x["link"], "meta"
        elif h:
            # owner, 23 Nov: s_<Meta ad ID> opens exactly this ad; the s_ number in Adheart's picture address is often
            # an older copy of the same creative (other dates, other reach), so it is never used
            row_link, link_source = ADHEART_AD + str(x["ad_id"]), "adheart"
        else:
            row_link, link_source = "", ""
        media = (h or {}).get("media") or []
        r = dict(x, landing=landing, landing_source=source if landing else "", landing_shop=shop,
                 display_link=link.get("caption") or x.get("shown_domain", ""),
                 available_on_meta=available, row_link=row_link, row_link_source=link_source,
                 in_adheart=bool(h), adheart_id=(h or {}).get("advertisementId", ""),
                 format=((h or {}).get("content") or {}).get("displayFormat", ""),
                 creative_preview=(media[0].get("previewUri") if media else ""),
                 adheart_status=((h or {}).get("activity") or {}).get("status", ""),
                 # copies of one creative share a group in Adheart ("this creative in 4 ads"): count once (rule 13)
                 creative_group=str(((h or {}).get("collation") or {}).get("id") or (media[0].get("originalRef") if media else "") or x["ad_id"]))
        if not row_link:
            r["drop"] = "taken down by Meta and not in Adheart"
        elif not landing:
            r["drop"] = "no landing link found"
        elif shop in NOT_A_SHOP:
            r["drop"] = f"lands on {shop or 'nothing'}, not a shop"
        why[r.get("drop", "kept")] += 1
        out.append(r)
    with open(d / "checked.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    kept = [r for r in out if not r.get("drop")]
    print("result:", dict(why))
    print("landing link from:", dict(Counter(r["landing_source"] for r in kept)))
    print("row link from:", dict(Counter(r["row_link_source"] for r in kept)))
    print("shop changed from the puller's guess:", sum(r["landing_shop"] != r["shop"] for r in kept))
    print("shops (real landing):", Counter(r["landing_shop"] for r in kept).most_common(15))
    funnels = Counter(r["landing"].split("?")[0].rstrip("/") for r in kept)
    print(f"{len(funnels)} funnels:", funnels.most_common(15))


if __name__ == "__main__":
    main()
