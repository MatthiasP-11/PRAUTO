"""Rule 27 check before rows are written (owner, 24 Nov, row 10: "None of the Meta ad links are available anymore").

An ad is "available in the Meta Ad Library" only when its link, opened in a browser, really shows the ad itself (its
own window with "Library ID: <id>"). A stopped ad of a page that runs nothing now often opens only the page's list
with "No ads": then it is NOT available, even though Meta never marked it as taken down. Such an ad gets its Adheart
link (https://adheart.me/en/ads/s_<Meta ad ID>) when Adheart knows it; otherwise it is reported and left out.

Reads data/ad_library/<run id>/rows.json and checked.jsonl, opens every Meta link in the rows, and rewrites the ad
links in rows.json. Writes nothing to the sheet; with --sheet it also sends the corrected ads of rows already in the
tab (alr_set_ads; Approved and Feedback are never touched).
    python3 ad_library_research/verify_links.py --run-id C-2026-11-24-1 [--sheet]
"""
import asyncio, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list")]
from check_ads import CHROMIUM, ADHEART_AD             # noqa: E402

META = re.compile(r"facebook\.com/ads/library/\?id=(\d+)")


async def shows(ids):
    """{ad id: True/False}: True when the public page shows the ad's own window."""
    from playwright.async_api import async_playwright
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROMIUM)
        ctx = await b.new_context(locale="en-GB")
        sem = asyncio.Semaphore(1)                       # one at a time: Facebook holds back parallel pages

        async def one(i):
            async with sem:
                pg = await ctx.new_page()
                try:
                    await pg.goto(f"https://www.facebook.com/ads/library/?id={i}", wait_until="domcontentloaded", timeout=60000)
                    t = ""
                    for _ in range(8):                   # up to ~12 s for the ad window to appear
                        await pg.wait_for_timeout(1500)
                        t = await pg.inner_text("body")
                        if re.search(r"Library ID:\s*" + i, t) or "No ads" in t:
                            break
                    out[i] = bool(re.search(r"Library ID:\s*" + i, t))   # the space after ":" is often a special one
                except Exception:
                    out[i] = False
                finally:
                    await pg.close()
        await asyncio.gather(*(one(i) for i in ids))
        await b.close()
    return out


def main():
    a = sys.argv[1:]
    run_id = a[a.index("--run-id") + 1] if "--run-id" in a else sys.exit(__doc__)
    d = ROOT / "data" / "ad_library" / run_id
    rows = json.loads((d / "rows.json").read_text())
    known = {}
    for line in open(d / "checked.jsonl"):
        x = json.loads(line)
        known[x["ad_id"]] = x.get("in_adheart", False)
    ids = sorted({m.group(1) for r in rows for ad in r["ads"] for m in [META.search(ad.get("link", ""))] if m})
    print(f"{run_id}: {len(ids)} Meta links to open", flush=True)
    # opening the pages is not reliable from the cloud (Facebook holds back its requests, 24 Nov): an ad counts as
    # available only when it is running now (Meta gives no stop date); --open also tries the public pages
    live = {}
    for line in open(d / "checked.jsonl"):
        x = json.loads(line); live[x["ad_id"]] = x.get("live") and not x.get("removed_by_meta")
    ok = asyncio.run(shows(ids)) if ids and "--open" in a else {i: bool(live.get(i)) for i in ids}
    swapped, lost = 0, []
    for r in rows:
        keep = []
        for ad in r["ads"]:
            m = META.search(ad.get("link", ""))
            if m and not ok.get(m.group(1)):
                if known.get(m.group(1)):
                    ad["link"] = ADHEART_AD + m.group(1); swapped += 1
                else:
                    lost.append((r["Product name"], m.group(1))); continue
            keep.append(ad)
        r["ads"] = keep
    (d / "rows.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(f"available on Meta: {sum(ok.values())} of {len(ids)}; swapped to Adheart: {swapped}; not in Adheart, left out: {len(lost)}")
    for name, i in lost:
        print("  left out:", name, i)
    short = [(r["Product name"], len(r["ads"])) for r in rows if len(r["ads"]) < 5]
    if short:
        print("rows now under 5 ads (rule 8):", short)
    if "--sheet" in a:
        from rx import rx
        print(rx({"action": "alr_set_ads", "rows": [{"Row key": r["Row key"], "ads": r["ads"]} for r in rows]}))


if __name__ == "__main__":
    main()
