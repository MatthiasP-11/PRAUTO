"""Meta Ad Library page check: the links of the ads a Facebook page is running right now (no login, no API).

Opens the page's "see all ads" view with the Active filter and reads the l.facebook.com links of its ad cards.
Independent of Adheart, so it also sees ads Adheart has not picked up yet.
As a library: running_links(page_ids) -> {page_id: {"count": n or None, "links": [...]}} ; None = could not read.
"""
import asyncio, re, urllib.parse
from playwright.async_api import async_playwright

URL = "https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=ALL&media_type=all&search_type=page&view_all_page_id={}"


async def _one(ctx, pid, sem, out):
    async with sem:
        pg = await ctx.new_page()
        try:
            await pg.goto(URL.format(pid), wait_until="domcontentloaded", timeout=60000)
            await pg.wait_for_timeout(7000)
            for _ in range(3):
                await pg.mouse.wheel(0, 4000); await pg.wait_for_timeout(1200)
            links = await pg.eval_on_selector_all("a[href*='l.facebook.com/l.php']", "els=>els.map(e=>e.href)")
            u = [urllib.parse.parse_qs(urllib.parse.urlparse(l).query).get("u", [""])[0] for l in links]
            t = await pg.inner_text("body")
            m = re.search(r"~?\s*([\d,]+) results?", t)
            none = "No ads match" in t
            out[pid] = {"count": 0 if none else (int(m.group(1).replace(",", "")) if m else None),
                        "links": sorted(set(x for x in u if x))}
        except Exception:
            out[pid] = {"count": None, "links": []}
        await pg.close()


async def _run(pids):
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(locale="en-US", viewport={"width": 1200, "height": 1600})
        sem = asyncio.Semaphore(3)
        await asyncio.gather(*[_one(ctx, i, sem, out) for i in dict.fromkeys(pids)])
        await b.close()
    return out


def running_links(pids):
    return asyncio.run(_run(list(pids))) if pids else {}
