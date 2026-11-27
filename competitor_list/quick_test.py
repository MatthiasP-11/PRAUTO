"""Quick Funnelish test before the full check (owner, 27 Nov: active Funnelish competitors first).

For each candidate, in a few seconds: the shop's ads in Adheart (the same search the full check uses, so it is
cached for it), DNS (does the shop or its www point to Funnelish?) and a visit to its 3 most used funnel links and
its home page (Funnelish markers). No Meta, no browser, no "Found in", nothing written to the sheet.
Classes, in the order the full check takes them:
  1 "Funnelish + running"   Funnelish proof and Adheart shows running ads to the shop
  2 "Funnelish"             Funnelish proof
  3 "probably Funnelish"    pages don't load and at least 30% of the ad links look like funnel links
  4 "other"                 everything else with ads (a real non-Funnelish page, or unclear)
  - "no ads"                no ads in Adheart: not checked further
Usage: python3 competitor_list/quick_test.py data/competitors/rc2_cands.json   -> data/competitors/rc2_quick.json
"""
import json, sys, time
from pathlib import Path
import concurrent.futures as cf
sys.path.insert(0, str(Path(__file__).parent))
from adheart import shop_ads
from build_competitors import root, host_of
from bulk_competitors import fetch, dns_funnelish, funnel_style, link

ORDER = {"Funnelish + running": 1, "Funnelish": 2, "probably Funnelish": 3, "other": 4, "no ads": 9, "error": 9}


def quick(D):
    ads = shop_ads(D)
    if not ads: return {"class": "no ads", "ads": 0}
    on = [a for a in ads if root(host_of(link(a).get("uri", ""))) == D]
    running = sum(1 for a in on if a.get("activity", {}).get("status") == "ACTIVE")
    urls = {}
    for a in on:
        u = link(a).get("uri", "").split("?")[0]
        if u: urls[u] = urls.get(u, 0) + 1 + 3 * (a.get("activity", {}).get("status") == "ACTIVE")
    top = [u for u, _ in sorted(urls.items(), key=lambda x: -x[1]) if funnel_style(u)][:3] or \
          [u for u, _ in sorted(urls.items(), key=lambda x: -x[1])][:2]
    hosts = list(dict.fromkeys(host_of(u) for u in urls))[:2] or [D]
    checks = {u: fetch(u) for u in top}
    proof = any(c["fun"] >= 5 for c in checks.values())
    if not proof:
        for h in hosts[:1]: checks[f"https://{h}/"] = fetch(f"https://{h}/")
        proof = any(c["fun"] >= 5 for c in checks.values())
    dns = not proof and any(dns_funnelish(h) for h in hosts)
    real = any(c["code"] and c["code"] < 500 and not c["cf"] and not c["parked"] and root(host_of(u)) == D
               and (c["shopify"] or c["heyflow"] or c["size"] >= 3000) for u, c in checks.items())
    style = sum(1 for a in on if funnel_style(link(a).get("uri", "").split("?")[0]))
    if proof or dns: k = "Funnelish + running" if running else "Funnelish"
    elif not real and style >= 0.3 * max(len(on), 1): k = "probably Funnelish"
    else: k = "other"
    return {"class": k, "ads": len(ads), "on_shop": len(on), "running": running, "dns": dns}


def main():
    src = Path(sys.argv[1]); cands = json.load(open(src))
    out = src.with_name(src.name.replace("_cands", "_quick"))
    t0 = time.time()

    def one(c):
        try: r = quick(c["domain"])
        except Exception as e: r = {"class": "error", "error": str(e)[:120]}
        return {**c, **r}
    with cf.ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, cands))
    res.sort(key=lambda r: (ORDER[r["class"]], not r.get("proven"), -r.get("running", 0), -r.get("ads", 0)))
    json.dump(res, open(out, "w"), indent=0)
    from collections import Counter
    print(f"{len(res)} tested in {time.time() - t0:.0f}s:", dict(Counter(r["class"] for r in res)))


if __name__ == "__main__":
    main()
