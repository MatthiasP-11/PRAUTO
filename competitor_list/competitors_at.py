"""Collect Funnelish competitors from AdTruffle (step 1 of the competitor list).

Sweeps every Funnelish ad AdTruffle holds for our 11 countries (status any = running and stopped ads of the
last 60 days, reach >= 10,000), niche by niche, in reach bands past the 200-result cap. Each new ad counts
toward AdTruffle's API day limit (2,000), so the sweep stops at --max-new new ads; ads seen before are free.
Then it opens one ad per Facebook page in full to get its Meta ad ID (the Ad Library link), which the
resolver later turns into the Meta page ID.

Usage: python3 competitors_at.py [--max-new 1400]
Writes data/competitors/at_ads.jsonl (every ad seen) and data/competitors/at_pages.json (page -> one Meta ad id).
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "product_research"))  # sweep.py: the AdTruffle client
from sweep import call, key, COUNTRIES, NICHES

OUT = Path("data/competitors"); OUT.mkdir(parents=True, exist_ok=True)


def main():
    max_new = int(sys.argv[sys.argv.index("--max-new") + 1]) if "--max-new" in sys.argv else 1400
    k = key()
    seen = {}
    f_ads = OUT / "at_ads.jsonl"
    if f_ads.exists():
        for l in f_ads.open():
            a = json.loads(l); seen[a["id"]] = a
    # earlier sweeps are free to reuse
    for p in Path("data").glob("*/sweep.jsonl"):
        for l in p.open():
            a = json.loads(l); seen.setdefault(a["id"], a)
    start_left = call("GET", "/usage", k)["data"]["api_daily_remaining"]
    base = {"status": "any", "technologies": ["funnelish"], "countries": COUNTRIES, "min_reach": 10000,
            "limit": 25, "sort": "reach_desc"}
    for niche in NICHES:
        max_reach = None
        while True:
            q = dict(base, niches=[niche])
            if max_reach is not None: q["max_reach"] = max_reach
            got, cursor, low = 0, None, None
            while True:
                d = call("POST", "/ads/search", k, dict(q, cursor=cursor) if cursor else q)
                for a in d.get("data", []):
                    got += 1; seen[a["id"]] = a
                    low = a["reach"] if low is None else min(low, a["reach"])
                cursor = d.get("next_cursor")
                if not cursor: break
            left = call("GET", "/usage", k)["data"]["api_daily_remaining"]
            print(f"{niche} band<{max_reach}: {got} ads, total {len(seen)}, API left {left}", flush=True)
            with f_ads.open("w") as f:
                for a in seen.values(): f.write(json.dumps(a) + "\n")
            if start_left - left >= max_new:
                break
            if got >= 190 and low and low > 10000:
                max_reach = low - 1; continue
            break
        if start_left - left >= max_new:
            print("stopped at the new-ad budget", flush=True); break
    # one Meta ad id per AdTruffle page (the full ad is free once seen)
    pages = json.loads((OUT / "at_pages.json").read_text()) if (OUT / "at_pages.json").exists() else {}
    best = {}
    for a in seen.values():
        if a.get("technology") != "funnelish": continue
        pid = a["page"]["id"]
        if pid not in best or a["reach"] > best[pid]["reach"]: best[pid] = a
    for pid, a in best.items():
        if pid in pages: continue
        d = call("GET", f"/ads/{a['id']}", k).get("data", {})
        pages[pid] = {"page_name": a["page"]["name"], "store": a.get("store_domain"), "landing": a.get("landing_url"),
                      "meta_ad": (d.get("ad_library_url") or "").split("id=")[-1], "title": (d.get("landing_page") or {}).get("title")}
        if len(pages) % 25 == 0:
            (OUT / "at_pages.json").write_text(json.dumps(pages, indent=1, ensure_ascii=False))
    (OUT / "at_pages.json").write_text(json.dumps(pages, indent=1, ensure_ascii=False))
    print(json.dumps({"ads": len(seen), "pages": len(pages)}))


if __name__ == "__main__":
    main()
