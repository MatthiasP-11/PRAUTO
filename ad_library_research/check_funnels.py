"""Flow C, build step 6: checks the funnels the Ad 1 candidates land on (PLAN.md section 5, step 6; rules 1, 15-18, 29).

For every funnel (real landing link from check_ads.py, data/ad_library/<run id>/checked.jsonl):
  - Funnelish (rule 1): at least 5 "funnelish" markers in the page code, or DNS shows the host points to Funnelish
    (same proof as the competitor list). Pictures loaded from Shopify's servers don't count against it; a page
    without that proof that uses Shopify is a Shopify page (never allowed for Ad 1).
  - Online: not Funnelish's own error page ("Go to Homepage" / "Contact Support"), not parked, not a bot check.
    A bot check (Cloudflare) is reported, never worked around (CLAUDE.md).
  - Advertorial or order page: a page with prices is the order page; a page without prices is the advertorial or
    listicle, and its order button is clicked (up to 2 steps) to reach the order page (rule 28: ADV/LIS and PP link).
  - Prices on the order page, the cheapest one, and the price of 1 piece (rule 16: at most EUR 65 or the same in CHF,
    GBP, kr; the row shows the 1-piece price in local currency and in EUR).
  - Variants (rule 17): drop-down lists and their choices on the order page, for the judged step.
  - Quiz (rule 18): "quiz" in the address, or many answer buttons before any price.
  - Product picture (rule 29): the best-ranked picture of the order page (product_image.py: logos, badges, flags and
    odd shapes left out), else the share picture (og:image), else the largest picture. Checked by eye later.
Writes data/ad_library/<run id>/funnels.jsonl. Writes nothing to the sheet. Run from the repo root:
    python3 ad_library_research/check_funnels.py --run-id C-2026-11-24-1 [--all]   (--all: also the fillers' funnels)
"""
import asyncio, json, re, sys, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list")]
from pull_ads import root                              # noqa: E402
from product_image import JS_IMAGES, candidates        # noqa: E402

CHROMIUM = "/opt/pw-browsers/chromium"
PARKED = re.compile(r"for sale|buy this domain|parkingcrew|sedoparking|bodis\.com|afternic|dan\.com/|domain is parked", re.I)
PRICE = re.compile(r"(€|EUR|CHF|£|GBP|\$|USD|kr\.?|SEK|DKK|NOK)\s?(\d{1,4}(?:[.,]\d{1,2})?)|(\d{1,4}(?:[.,]\d{1,2})?)\s?(€|EUR|CHF|£|GBP|\$|USD|kr\.?|SEK|DKK|NOK)(?![a-z])", re.I)
# order buttons in our markets' languages
CTA = ("a[href*='next-step'], a:has-text('order'), a:has-text('commander'), a:has-text('disponibilit'), "
       "a:has-text('bestellen'), a:has-text('kaufen'), a:has-text('Angebot'), a:has-text('bestel'), a:has-text('beställ'), "
       "a:has-text('bestil'), a:has-text('tilaa'), a:has-text('availability'), a:has-text('claim'), a:has-text('shop now'), "
       "a:has-text('verfügbar'), a:has-text('beschikbaar'), a:has-text('rabatt'), a:has-text('korting'), button:has-text('order')")
ARTICLE = re.compile(r"/(adv|advertorial|article|art|blog|listicle|pre|presell|lp-adv|ontdek-nu|entdecken|decouvrir|découvrir|discover|lees-meer|mehr-erfahren)(/|$|[-_])", re.I)
QUIZ = re.compile(r"\bquiz|your answers|takes \d+ seconds|answer (?:a few|\d+) (?:short |quick )?questions|beantwoord|beantworte|répondez", re.I)
CUR = {"$": "USD", "usd": "USD", "€": "EUR", "eur": "EUR", "chf": "CHF", "£": "GBP", "gbp": "GBP", "kr": "kr", "kr.": "kr", "sek": "SEK", "dkk": "DKK", "nok": "NOK"}


def raw(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25)
        return r.status, r.read().decode("utf8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf8", "ignore")
    except Exception:
        return 0, ""


def dns_funnelish(host):
    for n in dict.fromkeys([host, host if host.startswith("www.") else "www." + host]):
        try:
            j = json.load(urllib.request.urlopen(f"https://dns.google/resolve?name={n}&type=CNAME", timeout=15))
        except Exception:
            continue
        if any("funnelish" in a.get("data", "").lower() for a in j.get("Answer", [])):
            return True
    return False


def prices(text):
    out = []
    for m in PRICE.finditer(text):
        cur, num = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        try:
            out.append((float(num.replace(",", ".")), CUR.get(cur.lower(), cur)))
        except ValueError:
            pass
    return out


ONE = re.compile(r"\b1\s?x\b|\b1\s?(?:pc|pcs|piece|pièce|unité|stuk|stück|kpl|stk|bottle|flasche|flacon|fles|tube|set)\b|"
                 r"\b(?:buy|kaufe|kauf|achetez|achète|koop|köp|køb|osta|compra)\s+1\b", re.I)


NEXT = re.compile(r"\b[2-6]\s?x\b|\b(?:buy|kaufe|kauf|achetez|koop|köp|køb|osta)\s+[2-6]\b|\b[2-6]\s?(?:pcs|pieces|pièces|stuks|stück|bottles|flaschen)\b", re.I)
SAVE = re.compile(r"(?:save|spare|sparen|économisez|bespaar|spar|säästä|sparar)\s*:?\s*(?:[€£$]|CHF)?\s?\d+(?:[.,]\d{1,2})?\s?(?:€|£|\$|kr|CHF)?", re.I)


def one_piece(text):
    """Price of 1 piece (owner, 24 Nov: the row shows the 1-piece price, never a bundle's price per piece): the first
    price after a "1x ..." offer box; else the first price after the product title ("Name™ | ..."); else ""."""
    t = " ".join(text.split())
    for m in ONE.finditer(t):
        box = t[m.end():m.end() + 200]
        nxt = NEXT.search(box)                  # the 1-piece box ends where the 2- or 3-piece box starts
        box = box[:nxt.start()] if nxt else box
        box = SAVE.sub(" ", box)                 # "save $19", "Spare 30 €" are savings, not prices
        ps = prices(box)
        if ps:
            v = min(ps)                          # the crossed-out price is the higher one
            return f"{v[0]:g} {v[1]}"
    m = re.search(r"[™®][^|]{0,40}\|", t)
    if m:
        ps = prices(t[m.end():m.end() + 300])[:2]   # "€70 €34,95" or "24,95€ 50,00€": the crossed-out price is the higher one
        if ps:
            v = min(ps)
            return f"{v[0]:g} {v[1]}"
    return ""


async def page_facts(pg):
    text = await pg.inner_text("body")
    return {"url": pg.url.split("#")[0], "text": text, "prices": prices(text),
            "offline": "Go to Homepage" in text and "Contact Support" in text and "funnelish" in text.lower(),
            "selects": await pg.eval_on_selector_all("select", "els=>els.map(s=>[...s.options].map(o=>o.text.trim()).slice(0,12))"),
            "answers": await pg.locator("input[type=radio], [class*=quiz] button, [class*=answer]").count(),
            "og_image": await pg.evaluate("()=>(document.querySelector('meta[property=\"og:image\"]')||{}).content||''"),
            "images": await pg.evaluate(JS_IMAGES),
            "big_image": await pg.evaluate("()=>{let b='',a=0;for(const i of document.images){const s=i.naturalWidth*i.naturalHeight;"
                                           "if(s>a){a=s;b=i.currentSrc||i.src}}return b}")}


ANY = ("a[href]:visible:not([href^='mailto']):not([href*='facebook']):not([href*='privacy']):not([href*='terms'])"
       ":not([href*='contact']):not([href*='instagram']), button:visible")


async def settle(pg):
    """Let a page load without waiting for it to go fully quiet (Shopify pages never do), and give pages that forward
    by script (e.g. listicle.amberyne.com) a few seconds."""
    try:
        await pg.wait_for_load_state("domcontentloaded", timeout=30000)
    except Exception:
        pass
    for _ in range(8):
        await pg.wait_for_timeout(1500)
        try:
            if len(await pg.inner_text("body")) > 1500:
                break
        except Exception:
            pass


async def click_through(pg):
    """Owner, 24 Nov (PLAN.md step 6): click a visible button or link; they all lead to the order page. Tries the known
    order buttons first, then any visible link or button, until one leads to another page (also in a new tab, and
    also on another address such as a Shopify product page). Returns (page, moved)."""
    known = pg.locator(", ".join(c.strip() + ":visible" for c in CTA.split(", ")))
    tries = [known.nth(i) for i in range(min(await known.count(), 3))]
    # any visible link or button, but not links to a site's home page (logos)
    hrefs = await pg.eval_on_selector_all("a[href]", "els=>els.map(e=>e.offsetParent? e.href : '')")
    anyl = pg.locator(ANY)
    n = await anyl.count()
    deep = [i for i in range(n)]
    good = []
    for i in deep:
        h = await anyl.nth(i).get_attribute("href") or ""
        if re.sub(r"^https?://[^/]+", "", h).strip("/#") or h.startswith("#") is False and not h:
            good.append(i)
    pick = [good[0], good[len(good) // 2], good[-1]] if good else [i for i in sorted({n - 1, n // 2, 0}) if n]
    tries += [anyl.nth(i) for i in dict.fromkeys(pick)]
    before = pg.url.split("#")[0]
    for cta in tries:
        try:
            await cta.scroll_into_view_if_needed(timeout=5000)
            pages = len(pg.context.pages)
            await cta.click(timeout=10000)
            for _ in range(20):                  # up to ~20 s: same tab moves on, or a new tab opens
                await pg.wait_for_timeout(1000)
                if pg.url.split("#")[0] != before:
                    await settle(pg)
                    return pg, True
                if len(pg.context.pages) > pages:
                    new = pg.context.pages[-1]
                    await settle(new)
                    await pg.close()
                    return new, True
        except Exception:
            continue
    return pg, False


async def one(ctx, u, sem):
    async with sem:
        host = re.sub(r"^https?://", "", u).split("/")[0].lower()
        code, h = await asyncio.to_thread(raw, u)
        r = {"funnel": u, "shop": root(host), "http": code, "markers": h.lower().count("funnelish"),
             "shopify": "cdn.shopify" in h or "Shopify.theme" in h,
             "bot_check": "Performing security verification" in h or "challenge-platform" in h,
             "parked": bool(PARKED.search(h[:20000])) or (0 < len(h) < 3000)}
        r["dns_funnelish"] = await asyncio.to_thread(dns_funnelish, host) if r["markers"] < 5 else False
        # same proof as the competitor list: 5+ markers or DNS. Funnelish pages often load pictures from Shopify's
        # servers, so "cdn.shopify" alone does not make a page a Shopify page
        r["funnelish"] = r["markers"] >= 5 or r["dns_funnelish"]
        r["shopify_page"] = r["shopify"] and not r["funnelish"]
        pg = await ctx.new_page()
        steps = []
        try:
            await pg.goto(u, wait_until="networkidle", timeout=60000)
            f = await page_facts(pg)
            steps.append(f)
            for _ in range(3):                         # advertorial -> (second article) -> order page (owner: up to 3)
                # an advertorial or article can mention prices in its text: click on while the address says so
                if f["offline"] or (f["prices"] and not ARTICLE.search(f["url"].split("?")[0])) or "/products/" in f["url"] \
                        or QUIZ.search(f["text"][:3000]):
                    break                              # order page (also a Shopify product page) or a quiz: stop
                pg, moved = await click_through(pg)
                if not moved:
                    break
                f = await page_facts(pg)
                steps.append(f)
        except Exception as e:
            r["error"] = str(e)[:120]
        finally:
            await pg.close()
        first, last = (steps[0], steps[-1]) if steps else ({}, {})
        r["offline"] = bool(first.get("offline"))
        r["online"] = bool(steps) and not r["offline"] and not r["parked"] and not r["bot_check"] and 0 < code < 400
        r["adv_link"] = first.get("url", "") if len(steps) > 1 or ARTICLE.search(first.get("url", "")) else ""
        r["pp_link"] = last.get("url", "") if last.get("prices") or "/products/" in last.get("url", "") else ""
        ps = [p for p in last.get("prices", []) if p[0] >= 12]          # leaves out shipping, small "save 10 €" amounts
        r["prices"] = sorted({f"{v:g} {c}" for v, c in ps}, key=lambda s: float(s.split()[0]))[:12]
        r["cheapest"] = f"{min(ps)[0]:g} {min(ps)[1]}" if ps else ""
        r["one_piece"] = one_piece(last.get("text") or "")
        r["variants"] = [s for s in last.get("selects", []) if len(s) > 1]
        r["quiz"] = "quiz" in u.lower() or any("quiz" in s.get("url", "").lower() or QUIZ.search((s.get("text") or "")[:3000]) for s in steps) or \
            (first.get("answers", 0) >= 4 and not first.get("prices"))
        # owner, 27 Nov: the share picture or the biggest picture is often a logo, a person or a before/after shot.
        # First choice: the best-ranked picture of the order page (product_image.py); it is checked by eye before
        # the row is written.
        pics = sorted(candidates(last.get("images") or [], "", 1), key=lambda c: -c["score"])
        r["picture"] = (pics[0]["src"] if pics else "") or last.get("og_image") or last.get("big_image") or ""
        r["order_text"] = " ".join((last.get("text") or "").split())[:1500]
        r["adv_text"] = " ".join((first.get("text") or "").split())[:1500] if len(steps) > 1 else ""
        return r


async def run(urls):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROMIUM)
        ctx = await b.new_context(locale="en-GB", viewport={"width": 1280, "height": 900})
        sem = asyncio.Semaphore(3)
        res = await asyncio.gather(*(one(ctx, u, sem) for u in urls))
        await b.close()
    return res


def main():
    a = sys.argv[1:]
    run_id = a[a.index("--run-id") + 1] if "--run-id" in a else sys.exit(__doc__)
    d = ROOT / "data" / "ad_library" / run_id
    kept = [json.loads(l) for l in open(d / "checked.jsonl")]
    kept = [k for k in kept if not k.get("drop") and (k.get("candidate") or "--all" in a)]   # Ad 1 funnels only, unless --all
    ads = Counter(k["landing"].split("?")[0].split("#")[0].rstrip("/") for k in kept)
    print(f"{run_id}: {len(ads)} funnels from {len(kept)} ads", flush=True)
    res = asyncio.run(run(list(ads)))
    with open(d / "funnels.jsonl", "w") as f:
        for r in res:
            r["ad1_candidates"] = ads[r["funnel"]]
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("Funnelish:", sum(r["funnelish"] for r in res), "| online:", sum(r["online"] for r in res),
          "| Funnelish and online:", sum(r["funnelish"] and r["online"] for r in res),
          "| offline (Funnelish error page):", sum(r["offline"] for r in res), "| bot check:", sum(r["bot_check"] for r in res),
          "| order page found:", sum(bool(r["pp_link"]) for r in res), "| quiz:", sum(r["quiz"] for r in res))
    for r in sorted(res, key=lambda r: -r["ad1_candidates"]):
        print(f"  {r['ad1_candidates']:3} ads  {'F' if r['funnelish'] else '-'}{'' if r['online'] else ' OFFLINE' if r['offline'] else ' not online'}"
              f"  {r['funnel']}  -> PP {r['pp_link'] or '?'}  cheapest {r['cheapest'] or '?'}"
              f"{'  variants ' + str(len(r['variants'])) if r['variants'] else ''}{'  QUIZ' if r['quiz'] else ''}", flush=True)


if __name__ == "__main__":
    main()
