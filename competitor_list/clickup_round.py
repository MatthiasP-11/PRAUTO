"""New shops from ClickUp (owner, 15 Dec: the "other stores" chain is finished; next source ClickUp).

Reads the competitor links ("Competitor ADV", "Competitor PP") of every card in data/catalogue.json
(product_research/catalogue.py builds it) and keeps the shops not in the tab, not checked before (not_listed.jsonl),
not our own, not random-looking. Writes data/competitors/<out>_cands.json for quick_test.py, then the full check runs
with --dry-run as in next_round.py. Shops from ClickUp only are "Not proven" (owner's rule), unless they are
other stores of proven shops.
Usage: python3 competitor_list/clickup_round.py --out cu1
"""
import json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_competitors import OWN, root, host_of
from sheet_state import read_rows, listed as listed_rows, proven_sets, checked
from junk import is_junk

URL = re.compile(r"https?://[^\s,;\"'<>)\]]+")
SKIP = ("facebook.com", "fb.com", "fb.me", "instagram.com", "adheart.me", "google.", "youtube.com", "tiktok.com",
        "afterlib.com", "clickup.com", "drive.google", "docs.google", "bit.ly", "amazon.", "aliexpress.", "shopify.com")


def main():
    cat = json.load(open("data/catalogue.json"))
    seen = Counter(); first = {}
    for t in cat if isinstance(cat, list) else cat.values():
        for k in ("comp_adv", "comp_pp"):
            v = t.get(k) or ""
            for u in URL.findall(v if isinstance(v, str) else " ".join(map(str, v))):
                d = root(host_of(u))
                if not d or "." not in d or any(s in d for s in SKIP): continue
                seen[d] += 1; first.setdefault(d, t.get("sku") or t.get("name") or "")
    rows = read_rows(); L = listed_rows(rows); done = checked(rows)
    proven, pother = proven_sets(rows); P = proven | pother
    new = [d for d in seen if d not in L and d not in done and d not in OWN]
    keep = [{"domain": d, "from": f"ClickUp {first[d]}", "from_status": "ClickUp", "proven": d in P, "cards": seen[d]}
            for d in sorted(new, key=lambda x: -seen[x]) if not is_junk(d)]
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "cu"
    json.dump(keep, open(f"data/competitors/{out}_cands.json", "w"), indent=0)
    print(f"ClickUp competitor shops: {len(seen)}; already in the tab {sum(d in L for d in seen)}, checked before "
          f"{sum(d in done and d not in L for d in seen)}; new {len(new)}, random-looking {len(new) - len(keep)} -> {len(keep)} to test")


if __name__ == "__main__":
    main()
