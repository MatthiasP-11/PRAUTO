"""Flow C: creative pictures and the duplicate check (owner, 25 Nov, PLAN.md rule 13).

"No duplicate creatives: the 6 ads of a row must all be different creatives. Ads whose picture or video is the same
(also when uploaded again under another ad ID) count as one; only the one with the highest reach stays."

Each ad gets a picture fingerprint (a 256-bit difference hash of its preview picture, robust to size changes):
  - Adheart's preview picture (media.previewUri) when Adheart knows the ad;
  - otherwise a screenshot of the creative on the ad's public Meta Ad Library page (opened slowly, one at a time).
    When Facebook holds back the cloud's visits, the ad gets no fingerprint: it is kept but flagged (owner, 25 Nov:
    "Don't put them out, just flag them"), in the row's Match note and with a light grey ad cell.
Two ads whose fingerprints differ in at most SAME bits are the same creative.
Fingerprints are kept in data/ad_library/creative_hashes.json (ad id -> hex, or "" when no picture could be had).
"""
import asyncio, io, json, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "ad_library" / "creative_hashes.json"
CHROMIUM = "/opt/pw-browsers/chromium"
SAME = 12


def dhash(data):
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("L").resize((17, 16))
    p = list(im.getdata())
    return sum(1 << i for i in range(256) if p[(i // 16) * 17 + i % 16] > p[(i // 16) * 17 + i % 16 + 1])


def same(a, b):
    return a is not None and b is not None and bin(a ^ b).count("1") <= SAME


def load():
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def save(c):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(c))


def from_url(u):
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        return dhash(urllib.request.urlopen(req, timeout=30).read())
    except Exception:
        return None


async def from_meta(ids):
    """{ad id: fingerprint or None} from screenshots of the creative on the public Ad Library page."""
    from playwright.async_api import async_playwright
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROMIUM)
        ctx = await b.new_context(locale="en-GB", viewport={"width": 1280, "height": 1600})
        for i in ids:
            pg = await ctx.new_page(); h = None
            try:
                await pg.goto(f"https://www.facebook.com/ads/library/?id={i}", wait_until="domcontentloaded", timeout=60000)
                await pg.wait_for_selector("div[role=dialog]", timeout=15000)
                await pg.wait_for_timeout(3000)
                if re.search(r"Ad isn.t in the Ad Library", await pg.inner_text("body")):
                    raise RuntimeError("held back or not in the library: no creative")
                # the biggest picture or video in the ad window is the creative; Facebook's own drawings (static
                # files, e.g. the "Ad isn't in the Ad Library" picture) never count
                els = await pg.query_selector_all("div[role=dialog] img, div[role=dialog] video")
                best, area = None, 0
                for e in els:
                    src = await e.evaluate("e => e.currentSrc || e.src || e.poster || ''")
                    if "scontent" not in src and "fbcdn.net/v/" not in src:
                        continue
                    bb = await e.bounding_box()
                    if bb and bb["width"] >= 150 and bb["height"] >= 150 and bb["width"] * bb["height"] > area:
                        best, area = e, bb["width"] * bb["height"]
                if best:
                    h = dhash(await best.screenshot())
            except Exception:
                pass
            finally:
                await pg.close()
            out[i] = h
            await asyncio.sleep(4)
        await b.close()
    return out


def fingerprints(ads, meta=True):
    """{ad id: int fingerprint or None} for ads given as {ad_id, creative_preview}; uses and fills the cache."""
    c, out, todo = load(), {}, []
    for a in ads:
        i = a["ad_id"]
        if c.get(i):
            out[i] = int(c[i], 16); continue
        h = from_url(a["creative_preview"]) if a.get("creative_preview") else None
        if h is None:
            todo.append(i)
        else:
            c[i] = format(h, "x")
        out[i] = h
    if todo and meta:
        got = asyncio.run(from_meta(todo))
        for i, h in got.items():
            out[i] = h
            if h is not None:
                c[i] = format(h, "x")
    save(c)
    return out


def dedupe(ads, fp):
    """Keeps the first ad of each creative (pass ads best first). Returns (kept, dropped).
    Videos are never dropped (owner, 25 Nov: the same cover or hook can hide a different variation; the owner checks
    videos by hand). Only image ads are compared."""
    kept, dropped = [], []
    for a in ads:
        if (a.get("format") or "").upper() != "VIDEO" and any(
                (k.get("format") or "").upper() != "VIDEO" and same(fp.get(a["ad_id"]), fp.get(k["ad_id"])) for k in kept):
            dropped.append(a)
        else:
            kept.append(a)
    return kept, dropped
