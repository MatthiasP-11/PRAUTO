"""Turn Meta ad IDs into their Facebook page ID, page name and landing link (no login, no API lookups).

Opens each ad's public Ad Library page in headless Chromium. Everything is read only inside the ad's own
window (div[role=dialog]); the page around it can show unrelated ads (a hotel ad was picked up once).
  page ID   : the dialog's "see all ads of this page" link (view_all_page_id=...)
  page name : the page_name next to that page ID in the page data
  landing   : the l.facebook.com/l.php?u= links in the dialog
Usage: python3 resolve_ads.py ids.json [out.json]   (ids.json = a list of ad IDs; default out data/competitors/ad_resolved.json)
Results are saved every 20 ads, and IDs already in the output are skipped, so it can be stopped and restarted.
"""
import asyncio, json, re, sys, urllib.parse
from pathlib import Path
from playwright.async_api import async_playwright

ids = json.load(open(sys.argv[1]))
out = Path(sys.argv[2] if len(sys.argv) > 2 else "data/competitors/ad_resolved.json")
res = json.loads(out.read_text()) if out.exists() else {}


async def one(ctx, i, sem):
    async with sem:
        if i in res and not res[i].get("err"): return
        pg = await ctx.new_page()
        try:
            await pg.goto(f"https://www.facebook.com/ads/library/?id={i}", wait_until="domcontentloaded", timeout=60000)
            try: await pg.wait_for_selector("div[role=dialog] a[href*='view_all_page_id']", timeout=15000)
            except Exception: pass
            await pg.wait_for_timeout(1500)
            links = await pg.eval_on_selector_all("div[role=dialog] a", "els=>els.map(e=>e.href)")
            pid = next((re.search(r"view_all_page_id=(\d+)", l).group(1) for l in links if "view_all_page_id=" in l), "")
            u = [urllib.parse.parse_qs(urllib.parse.urlparse(l).query).get("u", [""])[0] for l in links if "l.facebook.com/l.php" in l]
            name = ""
            if pid:
                h = await pg.content()
                m = (re.search(r'"page_id":"%s"[^{}]{0,400}?"page_name":"((?:[^"\\]|\\.)*)"' % pid, h)
                     or re.search(r'"page_name":"((?:[^"\\]|\\.)*)"[^{}]{0,400}?"page_id":"%s"' % pid, h))
                if m: name = json.loads('"' + m.group(1) + '"')
            gone = "isn't available" in (await pg.inner_text("body"))[:3000] if not pid else False
            res[i] = {"page_id": pid, "page_name": name, "landing": next((x for x in u if x), ""),
                      "all": sorted(set(x for x in u if x))[:5], **({"gone": True} if gone else {})}
        except Exception as e:
            res[i] = {"err": str(e)[:80]}
        await pg.close()


def save():
    # merge with what other runs wrote meanwhile (two resolvers may share the file)
    disk = json.loads(out.read_text()) if out.exists() else {}
    for k2, v in res.items():
        if not (k2 in disk and not disk[k2].get("err") and v.get("err")): disk[k2] = v
    res.update(disk)
    out.write_text(json.dumps(disk, indent=0, ensure_ascii=False))


async def main():
    todo = [i for i in dict.fromkeys(ids) if not (i in res and not res[i].get("err"))]
    print(f"{len(todo)} to resolve, {len(res)} known", flush=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(locale="en-US", viewport={"width": 1000, "height": 1400})
        sem = asyncio.Semaphore(4)
        for k in range(0, len(todo), 20):
            await asyncio.gather(*[one(ctx, i, sem) for i in todo[k:k + 20]])
            save()
            if k % 200 == 0: print(f"  {k + 20}/{len(todo)}", flush=True)
        await b.close()
    print(len(res), "resolved,", sum(1 for v in res.values() if v.get("page_id")), "with a page ID")


if __name__ == "__main__":
    asyncio.run(main())
