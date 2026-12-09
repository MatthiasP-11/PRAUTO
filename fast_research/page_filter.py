"""Page filter (owner, 8 Dec): before Meta is asked, keep a Facebook page only if most of its ads go to shops on the
competitor list. Big pages that are not competitors (gyms, price sites, Meta's own pages, brands reached through the
"other stores" chains) run thousands of ads and used up most of Meta's limit on 4 Dec.

For every page of data/fast/pages.json, Adheart is asked for the page's newest ads of the last WINDOW days (one
question, up to 100 ads). An ad counts as "listed" when its link goes to a shop of the competitor list that is not
in ad_library_research/not_competitors.txt. Ads without a link don't count either way.
  keep   at least SHARE of the ads with a link go to listed shops
  keep   Adheart shows no ads with a link in the window (unknown: Meta is still asked, these pages are cheap)
  drop   otherwise
The answer is remembered in data/fast/page_filter.json (and the memory copy in fast_research/memory/) for
RECHECK days, so the next run only asks Adheart about new pages. step2_reach.py skips the dropped pages.
    python3 fast_research/page_filter.py [--share 0.5] [--recheck-shop DOMAIN[,DOMAIN...]]
"""
import concurrent.futures as cf, datetime as dt, gzip, json, sys
from urllib.parse import urlparse
from common import DATA, ROOT, SAVED, TODAY, Step
import adheart as A

WINDOW, RECHECK = 60, 14
SHARE = float(sys.argv[sys.argv.index("--share") + 1]) if "--share" in sys.argv else 0.5
F, FS = DATA / "page_filter.json", SAVED / "page_filter.json.gz"


def host(u):
    h = urlparse(u or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def load():
    if F.exists(): return json.loads(F.read_text())
    if FS.exists(): return json.loads(gzip.decompress(FS.read_bytes()))
    return {}


def save(d):
    raw = json.dumps(d, separators=(",", ":")).encode()
    F.write_bytes(raw); FS.write_bytes(gzip.compress(raw))


def page_ads(p):
    since = (TODAY - dt.timedelta(days=WINDOW)).isoformat()
    try:
        r = A._post("/advertisements:search", {"query": f'page.metaPageId = "{p}" startDate > "{since}"',
                                              "orderBy": "startDate desc", "pageSize": 100})
        return p, r.get("advertisements", []), r.get("nextPageToken") is not None
    except Exception as e:
        print("  adheart failed:", p, str(e)[:80], flush=True)
        return p, None, False


if __name__ == "__main__":
    P = json.loads((DATA / "pages.json").read_text())
    notcomp = {l.strip().lower() for l in (ROOT / "ad_library_research" / "not_competitors.txt").read_text().split()
               if l.strip() and not l.startswith("#")}
    listed = {d for d in P["shops"] if d and d not in notcomp}

    def shop_of(h):
        for d in (h, ".".join(h.split(".")[-2:]), ".".join(h.split(".")[-3:])):
            if d in listed: return d
        return None

    pf = load()
    old = (TODAY - dt.timedelta(days=RECHECK)).isoformat()
    todo = [p for p in P["pages"] if pf.get(p, {}).get("checked", "") < old]
    if "--recheck-shop" in sys.argv:              # ask again pages that counted this shop (e.g. after it left the list)
        ds = set(sys.argv[sys.argv.index("--recheck-shop") + 1].split(","))   # one domain or several, comma-separated
        todo += [p for p in P["pages"] if p in pf and ds & set(pf[p].get("shops", [])) and p not in todo]
    with Step(f"page filter ({len(todo)} pages to ask Adheart, {len(P['pages'])} in all)") as s:
        with cf.ThreadPoolExecutor(6) as ex:
            for n, (p, ads, more) in enumerate(ex.map(page_ads, todo), 1):
                if ads is None: continue
                links = [((x.get("funnel") or {}).get("link") or {}).get("uri", "") for x in ads]
                links = [l for l in links if l]
                hit = [shop_of(host(l)) for l in links]
                shops = sorted({h for h in hit if h})
                k = sum(1 for h in hit if h)
                pf[p] = {"checked": TODAY.isoformat(), "ads": len(ads), "more": more, "with_link": len(links),
                         "listed": k, "shops": shops[:5],
                         "max_days": max([(x.get("activity") or {}).get("activeDays") or 0 for x in ads] or [0]),
                         "title": ((ads[0].get("page") or {}).get("title") if ads else "")}
                if n % 300 == 0:
                    save(pf); print(f"  {n}/{len(todo)} pages", flush=True)
        for p, v in pf.items():
            v["keep"] = v["with_link"] == 0 or v["listed"] >= SHARE * v["with_link"]
        save(pf)
        pages = [p for p in P["pages"] if p in pf]
        kept = [p for p in pages if pf[p]["keep"]]
        sheet = [p for p in pages if not P["pages"][p].get("adheart")]
        s.note(f"kept {len(kept)} of {len(pages)} pages (share {SHARE:.0%}); only on the competitor list kept "
               f"{sum(1 for p in sheet if pf[p]['keep'])} of {len(sheet)}; found by Adheart (some also on the list) kept "
               f"{sum(1 for p in pages if P['pages'][p].get('adheart') and pf[p]['keep'])} of {len(pages) - len(sheet)}")
