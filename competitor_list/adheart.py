"""Adheart Meta Ads API (v1alpha) client and competitor profile.

The API key is a network secret in the cloud: the proxy adds the `apikey` header to requests to api.adheart.me,
so this code never holds it. On the Mac, the key is read from ADHEART_KEY (environment or macOS keychain) and sent itself. Searches over all years time out, so a search runs per date window.
  search(query)               -> every ad that matches (all windows, all pages), cached in data/competitors/adheart/
  shop_ads(domain)            -> ads whose main link is on the shop (any subdomain, http/https)
  page_ads(page_id)           -> every ad of one Facebook page
  slug_ads(slug, exclude)     -> ads whose link has /slug/ (the funnel's product name), on other shops
Usage: python3 adheart.py shop example.com | page 123 | slug flexisoin
"""
import json, sys, time, hashlib, datetime as dt, urllib.request, urllib.error, urllib.parse
from pathlib import Path
import concurrent.futures as cf
import os, shutil, subprocess

BASE = "https://api.adheart.me/meta-ads/v1alpha"
CACHE = Path("data/competitors/adheart"); CACHE.mkdir(parents=True, exist_ok=True)
TODAY = dt.date.today()


def _key():
    """ADHEART_KEY from the environment or the macOS keychain; none in the cloud (the proxy adds it)."""
    v = os.environ.get("ADHEART_KEY", "").strip()
    if not v and shutil.which("security"):
        r = subprocess.run(["security", "find-generic-password", "-s", "ADHEART_KEY", "-w"], capture_output=True, text=True)
        v = r.stdout.strip() if r.returncode == 0 else ""
    return v


HEADERS = {"Content-Type": "application/json"}
if _key(): HEADERS["apikey"] = _key()


def _post(path, body, tries=6):
    req = urllib.request.Request(BASE + path, json.dumps(body).encode(), HEADERS)
    for k in range(tries):
        try:
            return json.load(urllib.request.urlopen(req, timeout=150))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                ra = e.headers.get("Retry-After", "10"); time.sleep(int(ra) if ra.isdigit() else 30); continue
            if e.code in (500, 502, 503, 504) and k < tries - 1: time.sleep(5 * (k + 1)); continue
            raise RuntimeError(f"{e.code} {e.read()[:300]!r} activityid={e.headers.get('activityid')}")
        except Exception:
            if k < tries - 1: time.sleep(5 * (k + 1)); continue
            raise


def windows():
    """Date windows from today back to 2 years: newest first, one search each."""
    edges = [0, 30, 90, 180, 365, 730]
    out = []
    for a, b in zip(edges, edges[1:]):
        hi, lo = TODAY - dt.timedelta(days=a), TODAY - dt.timedelta(days=b)
        out.append(f'startDate > "{lo}"' + (f' startDate <= "{hi}"' if a else ""))
    return out


def _search_window(query, max_pages):
    for k in range(3):                         # a page token expires after 2 idle minutes: start the window again
        try:
            return _search_window1(query, max_pages)
        except Exception as e:
            if k == 2 or "PAGE_TOKEN_EXPIRED" not in str(e) and "pageToken" not in str(e):
                print(f"  adheart window failed: {query[-60:]} {str(e)[:80]}", flush=True)   # keep the other windows
                return []


def _search_window1(query, max_pages):
    ads, tok = [], None
    for _ in range(max_pages):
        body = {"query": query, "orderBy": "startDate desc", "pageSize": 100}
        if tok: body["pageToken"] = tok
        r = _post("/advertisements:search", body)
        ads += r.get("advertisements", [])
        tok = r.get("nextPageToken")
        if not tok: break
    return ads


def search(query, max_pages=10, refresh_days=1):
    f = CACHE / (hashlib.md5(f"{query}|{max_pages}".encode()).hexdigest() + ".json")
    if f.exists() and time.time() - f.stat().st_mtime < refresh_days * 86400:
        return json.loads(f.read_text())
    with cf.ThreadPoolExecutor(3) as ex:
        parts = list(ex.map(lambda w: _search_window(f"{query} {w}", max_pages), windows()))
    seen, ads = set(), []
    for a in (x for p in parts for x in p):
        if a["metaAdId"] not in seen: seen.add(a["metaAdId"]); ads.append(a)
    f.write_text(json.dumps({"query": query, "ads": ads}, ensure_ascii=False))
    return {"query": query, "ads": ads}


def shop_ads(domain):
    q = f'funnel.link.uri = ("https://{domain}/*" OR "http://{domain}/*" OR "https://{domain}" OR "*.{domain}/*" OR "*.{domain}")'
    return search(q)["ads"]


def page_ads(page_id):
    return search(f'page.metaPageId = "{page_id}"', max_pages=5)["ads"]


def slug_ads(slug, exclude=None):
    q = f'funnel.link.uri = "*/{slug}/*"' + (f' -funnel.link.uri = "*{exclude}*"' if exclude else "")
    return search(q, max_pages=3)["ads"]


if __name__ == "__main__":
    kind, arg = sys.argv[1], sys.argv[2]
    ads = {"shop": shop_ads, "page": page_ads, "slug": slug_ads}[kind](arg)
    print(len(ads), "ads")
    for a in ads[:10]:
        print(a["metaAdId"], a["page"].get("metaPageId"), a["page"].get("title"), a["activity"].get("status"),
              a["activity"].get("lastActiveDate"), a.get("funnel", {}).get("link", {}).get("uri"))
