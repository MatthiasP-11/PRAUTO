"""Round 2 of the competitor list: shops that are not on the owner's proven tabs.

Sources: the "Other stores" found for the round-1 shops (read back from the sheet), ClickUp competitor links,
AdTruffle stores with Funnelish, GetHookd ads with Funnelish landings. Writes data/competitors/round2_domains.json
(and 3 parts) for bulk_competitors.py --discover. It does NOT follow the other stores of round-2 shops
(that next step waits for the owner).
"""
import json, glob, sys
sys.path.insert(0, ".")
from build_competitors import root, host_of, OWN
sys.path.insert(0, "/tmp/claude-0/-home-user-PRAUTO/330fae8b-0d82-54bc-8b2f-e197d555e61d/scratchpad")
from rx import rx

proven = set(json.load(open("data/competitors/proven_domains.json")))
rows = rx({"action": "read_tab", "book": "main", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
h = rows[0]; oi = h.index("Other stores (same competitor)")
listed = {r[0].split()[0].lower() for r in rows[1:] if r and r[0]}
other = [x.strip().split()[0].lower() for r in rows[1:] if len(r) > oi and r[oi] for x in r[oi].split(",") if x.strip()]
cu = {root(x) for x in json.load(open("data/competitors/cu_links.json"))["comp_links"]}
at = {root(v.get("store") or "") for v in json.load(open("data/competitors/at_pages.json")).values() if v.get("store")}
gh = set()
for f in glob.glob("data/*/gethookd.jsonl"):
    for l in open(f):
        try: a = json.loads(l)
        except Exception: continue
        if (a.get("_funnelish") or 0) > 0: gh.add(root(host_of(a.get("landing_page") or "")))
done = set()
for f in glob.glob("data/competitors/bulk_state*.json"): done |= set(json.load(open(f))["done"])
for f in glob.glob("data/competitors/r2_state*.json") + glob.glob("data/competitors/recheck_state*.json"):
    # shops checked before; the ones skipped as "Not Funnelish" under the old rule are checked again
    done |= {d for d, v in json.load(open(f))["done"].items() if v != "not listed: Not Funnelish"}
# owner's order: other stores of proven shops, then ClickUp, then AdTruffle, then GetHookd
order = list(dict.fromkeys(other + sorted(cu) + sorted(at) + sorted(gh)))
todo = [d for d in order if d and "." in d and d not in proven and d not in listed and d not in OWN and d not in done]
print(f"other stores {len(set(other))}, clickup {len(cu)}, adtruffle {len(at)}, gethookd {len(gh)} -> {len(todo)} to check")
json.dump(todo, open("data/competitors/round2_domains.json", "w"))
for k in range(3): json.dump(todo[k::3], open(f"data/competitors/round2_part{k}.json", "w"))
