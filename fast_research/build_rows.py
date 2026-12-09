"""Builds Flow E's rows for "Ad Library Research" from the hand check: data/fast/judged.json plus a picks file.

picks file (JSON list), one entry per row Claude passed after reading:
  {"n": <number in judged.md>, "name": "Product name (what it is)", "category": "Health", "country": "NL",
   "price": "€24.95 for 1 piece", "note": "Match note text", "kind": "New funnel" | "Relaunch", "sku": "CHP..."}
Ad links follow rule 27 (Adheart first, Meta when Adheart doesn't show the creative). Writes
data/ad_library/<run id>/rows.json, so product_image.py can add the checked product picture; then
data/fast/rows_<run id>.json is a copy for step7_write.py.
    python3 fast_research/build_rows.py --run-id E-2026-12-09-1 --picks data/fast/picks.json
"""
import datetime as dt, json, sys
from common import DATA, ROOT, TODAY, load_memory

a = sys.argv[1:]
run_id = a[a.index("--run-id") + 1]
picks = json.loads(open(a[a.index("--picks") + 1]).read())
J = {r["n"]: r for r in json.loads((DATA / "judged.json").read_text())}
mem = load_memory()["ads"]
shops = json.loads((DATA / "pages.json").read_text())["shops"]


def days(x):
    end = dt.date.fromisoformat(x["stop"]) if x["stop"] else TODAY
    return (min(end, TODAY) - dt.date.fromisoformat(x["start"])).days + 1


rows = []
for p in picks:
    r = J[p["n"]]
    ads = []
    for x in r["ads"]:
        m = mem[x["id"]]
        link = f"https://adheart.me/en/ads/s_{x['id']}" if m.get("has_media") else f"https://www.facebook.com/ads/library/?id={x['id']}"
        ads.append({"link": link, "active_since": str(days(m)), "reach": m["reach"], "started_on": m["start"]})
    a1 = mem[r["ads"][0]["id"]]
    others = [mem[x["id"]] for x in r["ads"][1:]]
    sh = shops.get(r["competitor"], {})
    why = (f"Ad 1: {days(a1)} days ({a1['start']} to {a1['stop'] or 'running'}), {a1['reach']:,} reach "
           f"({a1['reach'] // days(a1):,} a day), inside the {r['ad1']['window']}-day window. {len(ads)} different ads of the same "
           f"competitor (pictures compared), all at least 12,000 reach and {min(o['reach'] // days(o) for o in others):,}+ a day. "
           f"Funnelish funnel online, price under €65.")
    rows.append({"Run date": TODAY.isoformat(), "Kind": p.get("kind", r["kind"]), "Market(s)": "CH",
                 "SKU": p.get("sku", r["clickup"][0]["sku"] if r["clickup"] and r["kind"] == "Relaunch" else ""),
                 "Product name": p["name"], "Category": p.get("category", "Health"),
                 "Products image link": p.get("image", ""),
                 "Proven competitor": "Yes" if sh.get("proven") == "Proven competitor" else "No",
                 "Tier": sh.get("tier", r.get("shop_tier", "")), "Competitor domain": r["competitor"],
                 "Original country": p.get("country", ""), "Competitor price": p.get("price", ""),
                 "ADV/LIS link": r.get("adv_link") or "", "PP link": r.get("pp_link") or r["funnel"],
                 "ads": ads, "Why it passed": why,
                 "Match note": (p.get("note", "") + f" Found by Flow E ({run_id}).").strip(),
                 "Row key": f"{run_id}|{r['competitor']}|{r['product']}"})
out = ROOT / "data" / "ad_library" / run_id
out.mkdir(parents=True, exist_ok=True)
(out / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
print(len(rows), "rows ->", out / "rows.json")
