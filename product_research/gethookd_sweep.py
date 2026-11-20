"""Sweep GetHookd for candidate ads under the owner's rules (second ad source next to AdTruffle).

GetHookd's REST API (https://app.gethookd.ai/api/v1) is authenticated with a Bearer token. In the cloud
the token is a network secret: the proxy adds it to every request to app.gethookd.ai, so this script sends
a placeholder header. Elsewhere set GETHOOKD_TOKEN.

Search: shops using Funnelish, delivered in our countries, EU reach >= --min-reach (default 20,000),
running >= 8 days, duplicate creative variants collapsed. Each result costs 0.01 credit (lookups are free).
Note: GetHookd's technology filter is per shop, not per page, so landing pages are re-checked for
Funnelish markers (img.funnelish.com) here; a page that cannot be fetched is kept with fun=-1.

Usage: python3 gethookd_sweep.py <out_dir> [--min-reach 20000] [--max-credits 40] [--status active|inactive]
Writes <out_dir>/gethookd.jsonl (every ad) and gethookd_report.json.
"""
import concurrent.futures as cf, datetime as dt, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

API = "https://app.gethookd.ai/api/v1"
COUNTRIES = "FR,BE,NL,GB,IE,DE,DK,SE,FI,AT,CH"


def call(path, params, tries=4):
    url = API + path + "?" + urllib.parse.urlencode(params)
    tok = os.environ.get("GETHOOKD_TOKEN") or "proxy-injected"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(15 * (i + 1)); continue
            sys.exit(f"GetHookd API error {e.code} on {path}: {e.read()[:300]!r}")
        except urllib.error.URLError as e:
            if i < tries - 1:
                time.sleep(5); continue
            sys.exit(f"GetHookd API unreachable: {e}")


def funnelish(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        h = urllib.request.urlopen(req, timeout=20).read().decode("utf8", "ignore")
        return h.count("img.funnelish.com"), h.count("cdn.shopify.com")
    except Exception:
        return -1, -1


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    min_reach, max_credits, status = arg("--min-reach", 20000), arg("--max-credits", 40.0), arg("--status", "")
    params = {"technologies": "funnelish", "location": COUNTRIES, "eu_total_reach": min_reach, "run-time": 8,
              "collapse_variants": 1, "per_page": 100, "sort_column": "start_date", "sort_direction": "desc"}
    if status:
        params["status"] = status
    ads, used, page, left = {}, 0.0, 1, None
    while True:
        d = call("/explore", dict(params, page=page))
        for a in d.get("data", []):
            ads[a["id"]] = a
        used += float(d.get("used_credits") or 0); left = d.get("remaining_credits")
        meta = d.get("meta", {})
        if page >= (meta.get("last_page") or page) or not d.get("data") or used >= max_credits:
            break
        page += 1
    urls = {(a.get("landing_page") or "").split("?")[0] for a in ads.values() if a.get("landing_page")}
    with cf.ThreadPoolExecutor(12) as ex:
        fun = dict(zip(urls, ex.map(funnelish, urls)))
    today = dt.date.today()
    with open(out / "gethookd.jsonl", "w") as f:
        for a in ads.values():
            u = (a.get("landing_page") or "").split("?")[0]
            a["_funnelish"], a["_shopify"] = fun.get(u, (-1, -1))
            days = a.get("days_active") or 0
            a["_reach_per_day"] = int((a.get("eu_total_reach") or 0) / max(days, 1))
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    rep = {"ads": len(ads), "pages": page, "landing_pages": len(urls),
           "funnelish_pages": sum(1 for v in fun.values() if v[0] >= 5),
           "unreachable_pages": sum(1 for v in fun.values() if v[0] < 0),
           "credits_used": round(used, 2), "credits_left": left, "date": today.isoformat()}
    (out / "gethookd_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
