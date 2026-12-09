"""Fast source per shop (9 Dec): asks GetHookd for each competitor-list shop of the given tiers (query = shop domain),
our countries, >= 12,000 EU reach, ads started in the last LOOKBACK days, one page of up to 100 ads per shop.
GetHookd's own Funnelish tag is per shop and misses some of ours, so this does not filter on it.
Writes data/fast/gh_shops/gethookd.jsonl for add_gethookd.py. 0.01 credit per ad.
    python3 fast_research/gh_shops.py [--tiers ABC] [--max-credits 150]
"""
import concurrent.futures as cf, datetime as dt, json, sys
from pathlib import Path
from common import DATA, ROOT
sys.path.insert(0, str(ROOT / "product_research"))
import gethookd_sweep as G

a = sys.argv[1:]
tiers = a[a.index("--tiers") + 1] if "--tiers" in a else "ABC"
cap = float(a[a.index("--max-credits") + 1]) if "--max-credits" in a else 150.0
shops = json.loads((DATA / "pages.json").read_text())["shops"]
notcomp = set((ROOT / "ad_library_research" / "not_competitors.txt").read_text().split())
todo = sorted(d for d, v in shops.items() if v.get("tier") in tiers and d not in notcomp)
since = (dt.date.today() - dt.timedelta(days=120)).isoformat()
out = DATA / "gh_shops"; out.mkdir(exist_ok=True)
used, n_ads = 0.0, 0


def ask(d):
    try:
        return d, G.call("/explore", {"query": d, "location": G.COUNTRIES, "eu_total_reach": 12000, "collapse_variants": 0,
                                       "per_page": 100, "sort_column": "start_date", "sort_direction": "desc",
                                      })
    except SystemExit as e:
        return d, {"error": str(e)}


print(len(todo), "shops", flush=True)
with open(out / "gethookd.jsonl", "w") as f, cf.ThreadPoolExecutor(4) as ex:
    for i, (d, r) in enumerate(ex.map(ask, todo), 1):
        if "error" in r:
            print(" ", d, r["error"][:150], flush=True); continue
        used += float(r.get("used_credits") or 0)
        for x in r.get("data", []):
            if d in (x.get("landing_page") or ""):
                f.write(json.dumps(x, ensure_ascii=False) + "\n"); n_ads += 1
        if i % 50 == 0: print(f"  {i}/{len(todo)} shops, {n_ads} ads, {used:.2f} credits", flush=True)
        if used >= cap: print("credit cap reached"); break
print(f"done: {n_ads} ads, {used:.2f} credits", flush=True)
