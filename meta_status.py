"""Check on Meta's public Ad Library whether ads are still active (no login, no API usage).

Opens https://www.facebook.com/ads/library/?id=<ad id> in headless Chromium and reads the ad's own window
(div[role=dialog]): Meta writes "Active" or "Inactive" at the top of it.
Usage: python3 meta_status.py id [id ...]   -> prints {id: "ACTIVE" | "INACTIVE" | "GONE" | "UNKNOWN"}
As a library: statuses(ids) -> dict.
"""
import asyncio, json, re, sys
from playwright.async_api import async_playwright


async def _one(ctx, i, sem, out):
    async with sem:
        pg = await ctx.new_page()
        try:
            await pg.goto(f"https://www.facebook.com/ads/library/?id={i}", wait_until="domcontentloaded", timeout=60000)
            try: await pg.wait_for_selector("div[role=dialog]:has-text('Library ID')", timeout=20000)
            except Exception: pass
            await pg.wait_for_timeout(1000)
            t = ""
            for dlg in await pg.query_selector_all("div[role=dialog]"):   # the page has 2 dialogs; the ad's has "Library ID"
                x = await dlg.inner_text()
                if "Library ID" in x: t = x.split("Library ID")[0]; break
            body = (await pg.inner_text("body"))[:3000]
            if re.search(r"^\s*Inactive\s*$", t, re.M): out[i] = "INACTIVE"
            elif re.search(r"^\s*Active\s*$", t, re.M): out[i] = "ACTIVE"
            elif "isn't available" in body or "not available" in body: out[i] = "GONE"
            else: out[i] = "UNKNOWN"
        except Exception:
            out[i] = "UNKNOWN"
        await pg.close()


async def _run(ids):
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(locale="en-US", viewport={"width": 1000, "height": 1400})
        sem = asyncio.Semaphore(3)
        await asyncio.gather(*[_one(ctx, i, sem, out) for i in dict.fromkeys(ids)])
        await b.close()
    return out


def statuses(ids):
    return asyncio.run(_run(list(ids))) if ids else {}


if __name__ == "__main__":
    print(json.dumps(statuses(sys.argv[1:]), indent=1))
