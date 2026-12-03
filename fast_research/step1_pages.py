"""Step 1: which Facebook pages to ask about, from the competitor list (tab "Funnelish Competitors").

Pages = the "Facebook page IDs" of the shops in the chosen tiers (default A). Each page keeps the shop it came
from and the shop's other stores, so ads of one competitor on several shops are seen as one competitor.
Writes data/fast/pages.json. Reads the sheet only.
    python3 fast_research/step1_pages.py [--tiers ABC]
"""
import json, re, sys
from common import DATA, Step

tiers = sys.argv[sys.argv.index("--tiers") + 1] if "--tiers" in sys.argv else "A"
with Step(f"step 1 pages (tiers {tiers})") as s:
    from rx import rx
    rows = rx({"action": "read_tab", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
    head, rows = rows[0], [dict(zip(rows[0], r)) for r in rows[1:]]
    dom = lambda v: str(v).split()[0].lower().replace("www.", "") if str(v).strip() else ""
    pages, shops = {}, {}
    for r in rows:
        d = dom(r["Shop domain"])
        others = [x.strip().lower().replace("www.", "") for x in str(r["Other stores (same competitor)"]).split(",") if x.strip()]
        shops[d] = {"tier": r["Tier"], "funnelish": r["Status"], "proven": r["Proven competitor"], "others": others,
                    "active": r["Active / not active"]}
        if r["Tier"] not in tiers:
            continue
        for p in re.findall(r"\d{6,}", str(r["Facebook page IDs"])):
            pages.setdefault(p, {"shops": []})["shops"].append(d)
    (DATA / "pages.json").write_text(json.dumps({"tiers": tiers, "pages": pages, "shops": shops}))
    s.note(f"{len(pages)} pages from {sum(1 for d in shops if shops[d]['tier'] in tiers)} shops")
