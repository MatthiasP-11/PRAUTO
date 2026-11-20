"""Round 2 of the competitor list: shops that are not on the owner's proven tabs.

Sources: the "Other stores" found for the round-1 shops (read back from the sheet), ClickUp competitor links,
AdTruffle stores with Funnelish, GetHookd ads with Funnelish landings. Writes data/competitors/round2_domains.json
(and 3 parts) for bulk_competitors.py --discover. It does NOT follow the other stores of round-2 shops
(that next step waits for the owner).
"""
import json, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_competitors import root, host_of, OWN
from sheet_state import read_rows, listed as listed_rows, other_stores, proven_sets, checked

def load(p, empty):                       # saved sources of an earlier session; a new session may not have them
    if os.path.exists(p): return json.load(open(p))
    print(f"{p} not found: that source is left out", file=sys.stderr); return empty

rows = read_rows()
proven, _ = proven_sets(rows)
L = listed_rows(rows); listed = set(L)
other = [x for r in L.values() for x in sorted(other_stores(r))]
cu = {root(x) for x in load("data/competitors/cu_links.json", {"comp_links": []})["comp_links"]}
at = {root(v.get("store") or "") for v in load("data/competitors/at_pages.json", {}).values() if v.get("store")}
gh = set()
for f in glob.glob("data/*/gethookd.jsonl"):
    for l in open(f):
        try: a = json.loads(l)
        except Exception: continue
        if (a.get("_funnelish") or 0) > 0: gh.add(root(host_of(a.get("landing_page") or "")))
done = checked(rows)
for f in glob.glob("data/competitors/r2_state*.json") + glob.glob("data/competitors/recheck_state*.json"):
    # shops skipped as "Not Funnelish" under the old rule (before 18 Nov) are checked again
    done -= {d for d, v in json.load(open(f))["done"].items() if v == "not listed: Not Funnelish"}
os.makedirs("data/competitors", exist_ok=True)
# owner's order: other stores of proven shops, then ClickUp, then AdTruffle, then GetHookd
order = list(dict.fromkeys(other + sorted(cu) + sorted(at) + sorted(gh)))
todo = [d for d in order if d and "." in d and d not in proven and d not in listed and d not in OWN and d not in done]
print(f"other stores {len(set(other))}, clickup {len(cu)}, adtruffle {len(at)}, gethookd {len(gh)} -> {len(todo)} to check")
json.dump(todo, open("data/competitors/round2_domains.json", "w"))
for k in range(3): json.dump(todo[k::3], open(f"data/competitors/round2_part{k}.json", "w"))
