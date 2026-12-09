"""Prints the result of meta_cost.py: Meta cost of kept vs dropped pages, good ads lost, and what a 5-day cut would do."""
import datetime as dt, json, sys
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import DATA, ROOT, TODAY

T = json.loads((DATA / "test_1208.json").read_text())
pf = json.loads((DATA / "page_filter.json").read_text())
shops = json.loads((DATA / "pages.json").read_text())["shops"]
notcomp = {l.strip().lower() for l in (ROOT / "ad_library_research" / "not_competitors.txt").read_text().split()
           if l.strip() and not l.startswith("#")}


def listed(u):
    h = urlparse(u or "").netloc.lower().removeprefix("www.")
    return any(d in shops and d not in notcomp for d in (h, ".".join(h.split(".")[-2:]), ".".join(h.split(".")[-3:])))


def days(b):
    end = dt.date.fromisoformat(b["stop"]) if b["stop"] else TODAY
    return (min(end, TODAY) - dt.date.fromisoformat(b["start"])).days + 1


print("group | pages | Meta questions | Meta answer time | ads sent | ads >=12k | of those to listed shops")
for g in ("keep", "drop"):
    P = [v for v in T["pages"].values() if v["group"] == g]
    big = [b for b in T["big"].values() if T["pages"][b["page"]]["group"] == g]
    good = [b for b in big if listed(b.get("link"))]
    print(f"{g:5} | {len(P):5} | {sum(v['questions'] for v in P):14} | {sum(v['seconds'] for v in P):14.0f}s | "
          f"{sum(v['ads'] for v in P):8} | {len(big):9} | {len(good)} (no Adheart link: {sum(1 for b in big if not b.get('link'))})")
for b in T["big"].values():
    if T["pages"][b["page"]]["group"] == "drop" and listed(b.get("link")):
        print("  good ad on a dropped page:", b["page"], pf[b["page"]].get("title"), b["reach"], b.get("link", "")[:70])

print("\n5-day cut (Meta's own dates), kept pages:")
big = [b for b in T["big"].values() if T["pages"][b["page"]]["group"] == "keep"]
good = [b for b in big if listed(b.get("link"))]
for D in (3, 5, 7):
    print(f"  ads >=12k to listed shops that ran under {D} days: {sum(1 for b in good if days(b) < D)} of {len(good)}")
P = [p for p, v in T["pages"].items() if v["group"] == "keep"]
short = [p for p in P if pf[p]["max_days"] < 5]
print(f"  kept pages whose newest Adheart ads all ran under 5 days: {len(short)} of {len(P)}; their Meta answer time "
      f"{sum(T['pages'][p]['seconds'] for p in short):.0f}s of {sum(T['pages'][p]['seconds'] for p in P):.0f}s; "
      f"good ads on them: {sum(1 for b in good if b['page'] in short)}")
print("\nMeta:", T.get("meta_stats"))
