"""No Meta questions: with the reach numbers already in the memory (3-5 Dec), how many useful ads (>= 12k reach,
link to a listed shop) are on pages the page filter drops? And are the pages of the rows in "Ad Library Research"
(Ad 1-6) kept?"""
import json, re, sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import DATA, ROOT, load_memory

mem = load_memory()["ads"]
pf = json.loads((DATA / "page_filter.json").read_text())
shops = json.loads((DATA / "pages.json").read_text())["shops"]
notcomp = {l.strip().lower() for l in (ROOT / "ad_library_research" / "not_competitors.txt").read_text().split()
           if l.strip() and not l.startswith("#")}


def listed(u):
    h = urlparse(u or "").netloc.lower().removeprefix("www.")
    return any(d in shops and d not in notcomp for d in (h, ".".join(h.split(".")[-2:]), ".".join(h.split(".")[-3:])))


c = Counter()
lost = Counter()
for i, a in mem.items():
    if a["reach"] < 12000 or a["page"] not in pf: continue
    k = "keep" if pf[a["page"]]["keep"] else "drop"
    good = listed(a.get("link"))
    c[(k, good)] += 1
    if k == "drop" and good: lost[(a["page"], pf[a["page"]].get("title"))] += 1
print("ads >= 12k in memory on filtered pages:")
for k in ("keep", "drop"):
    print(f"  {k}: {c[(k, True)]} to listed shops, {c[(k, False)]} other")
print("dropped pages with useful ads:", len(lost))
for (p, t), n in lost.most_common(15):
    print(f"  {p} {t}: {n} ads; listed {pf[p]['listed']} of {pf[p]['with_link']}, shops {pf[p]['shops']}")

sys.path.insert(0, str(ROOT / "competitor_list"))
from rx import rx
rows = rx({"action": "alr_rows"})["rows"]
res = Counter(); miss = []
for r in rows:
    approved = r.get("Approved") in (True, "TRUE", "true")
    for n in range(1, 7):
        m = re.search(r"(?:id=|/s_)(\d{8,})", str(r.get(f"Ad {n}") or ""))
        if not m or m.group(1) not in mem: continue
        p = mem[m.group(1)]["page"]
        if p not in pf: res["page not in this page list"] += 1; continue
        res[("kept" if pf[p]["keep"] else "dropped") + (" (approved row)" if approved else "")] += 1
        if not pf[p]["keep"]: miss.append((r["_row"], n, p, pf[p].get("title"), pf[p]["listed"], pf[p]["with_link"]))
print("\nads of the sheet rows (found in memory):", dict(res))
for x in miss: print("  dropped: row", x[0], "ad", x[1], "page", x[2], x[3], f"listed {x[4]} of {x[5]}")
