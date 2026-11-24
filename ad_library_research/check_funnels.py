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
  - Product picture (rule 29): the order page's share picture (og:image), else its largest picture.
Writes data/ad_library/<run id>/funnels.jsonl. Writes nothing to the sheet. Run from the repo root:
    python3 ad_library_research/check_funnels.py --run-id C-2026-11-24-1 [--all]   (--all: also the fillers' funnels)
"""
import asyncio, json, re, sys, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list")]
from pull_ads import root                              # noqa: E402

CHROMIUM = "/opt/pw-browsers/chromium"
PARKED = re.compile(r"for sale|buy this domain|parkingcrew|sedoparking|bodis\.com|afternic|dan\.com/|domain is parked", re.I)
PRICE = re.compile(r"(€|EUR|CHF|£|GBP|kr\.?|SEK|DKK|NOK)\s?(\d{1,4}(?:[.,]\d{1,2})?)|(\d{1,4}(?:[.,]\d{1,2})?)\s?(€|EUR|CHF|£|GBP|kr\.?|SEK|DKK|NOK)(?![a-z])", re.I)
# order buttons in our markets' languages
CTA = ("a[href*='next-step'], a:has-text('order'), a:has-text('commander'), a:has-text('disponibilit'), "
       "a:has-text('bestellen'), a:has-text('kaufen'), a:has-text('Angebot'), a:has-text('bestel'), a:has-text('beställ'), "
       "a:has-text('bestil'), a:has-text('tilaa'), a:has-text('availability'), a:has-text('claim'), a:has-text('shop now'), "
       "a:has-text('verfügbar'), a:has-text('beschikbaar'), a:has-text('rabatt'), a:has-text('korting'), button:has-text('order')")
ARTICLE = re.compile(r"/(adv|advertorial|article|art|blog|listicle|pre|presell|lp-adv|ontdek-nu|entdecken|decouvrir|découvrir|discover|lees-meer|mehr-erfahren)(/|$|[-_])", re.I)
CUR = {"€": "EUR", "eur": "EUR", "chf": "CHF", "£": "GBP", "gbp": "GBP", "kr": "kr", "kr.": "kr", "sek": "SEK", "dkk": "DKK", "nok": "NOK"}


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


ONE = re.compile(r"\b1\s?x\b|\b1\s?(?:pc|pcs|piece|pièce|unité|stuk|stück|kpl|stk)\b", re.I)


def one_piece(text):
    """Price of 1 piece (owner, 24 Nov: the row shows the 1-piece price, never a bundle's price per piece): the first
    price after a "1x ..." offer box; else the first price after the product title ("Name™ | ..."); else ""."""
    t = " ".join(text.split())
    for m in ONE.finditer(t):
        ps = prices(t[m.end():m.end() + 160])
        if ps:
            return f"{ps[0][0]:g} {ps[0][1]}"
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
            "big_image": await pg.evaluate("()=>{let b='',a=0;for(const i of document.images){const s=i.naturalWidth*i.naturalHeight;"
                                           "if(s>a){a=s;b=i.currentSrc||i.src}}return b}")}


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
            for _ in range(2):                         # advertorial -> order page
                # an advertorial or article can mention prices in its text: click on while the address says so
                if f["offline"] or (f["prices"] and not ARTICLE.search(f["url"].split("?")[0])):
                    break
                # click a VISIBLE order button: pages often hold hidden copies (sticky or mobile bars), and clicking
                # one of those times out (24 Nov: Oravelle, skincu.com, amberyne.com and others were missed so)
                cta = pg.locator(", ".join(c.strip() + ":visible" for c in CTA.split(", "))).first
                if not await cta.count():
                    # owner, 24 Nov: on these pages every button leads to the order page, so any visible link or
                    # button will do (not menus, social or legal links)
                    cta = pg.locator("a[href]:visible:not([href^='mailto']):not([href*='facebook']):not([href*='privacy'])"
                                     ":not([href*='terms']):not([href*='contact']), button:visible").last
                if not await cta.count():
                    break
                before = pg.url.split("#")[0]
                try:
                    await cta.scroll_into_view_if_needed(timeout=5000)
                    await cta.click(timeout=10000)
                    await pg.wait_for_url(lambda x: x.split("#")[0] != before, timeout=25000)
                    await pg.wait_for_load_state("networkidle", timeout=60000)
                except Exception:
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
        r["pp_link"] = last.get("url", "") if last.get("prices") else ""
        ps = [p for p in last.get("prices", []) if p[0] >= 12]          # leaves out shipping, small "save 10 €" amounts
        r["prices"] = sorted({f"{v:g} {c}" for v, c in ps}, key=lambda s: float(s.split()[0]))[:12]
        r["cheapest"] = f"{min(ps)[0]:g} {min(ps)[1]}" if ps else ""
        r["one_piece"] = one_piece(last.get("text") or "")
        r["variants"] = [s for s in last.get("selects", []) if len(s) > 1]
        r["quiz"] = "quiz" in u.lower() or any("quiz" in s.get("url", "").lower() for s in steps) or \
            (first.get("answers", 0) >= 4 and not first.get("prices"))
        r["picture"] = last.get("og_image") or last.get("big_image") or ""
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
