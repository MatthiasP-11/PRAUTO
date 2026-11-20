"""Round 3 of the competitor list ("Following other stores"): the "Other stores" of the shops added in round 2,
that aren't in the sheet or checked yet. Also updates proven_other.json so that other stores of proven shops
stay proven, also several links deep (they are the same competitor). Writes round3_part{0,1,2}.json.
Options: --from shops.json (follow only these shops), --out name (writes name_part{k}.json)."""
import json, glob, sys
sys.path.insert(0, ".")
from build_competitors import OWN
sys.path.insert(0, "/tmp/claude-0/-home-user-PRAUTO/330fae8b-0d82-54bc-8b2f-e197d555e61d/scratchpad")
from rx import rx

C = "data/competitors/"
proven = set(json.load(open(C + "proven_domains.json")))
pother = set(json.load(open(C + "proven_other.json")))
rows = rx({"action": "read_tab", "book": "main", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
h = rows[0]; oi = h.index("Other stores (same competitor)")
links = {}
for r in rows[1:]:
    if r and r[0]:
        links[r[0].split()[0].lower()] = {x.strip().split()[0].lower() for x in (r[oi] if len(r) > oi else "").split(",") if x.strip()}
listed = set(links)
r2 = {}
for f in glob.glob(C + "r3_state*.json"): r2.update(json.load(open(f))["done"])
r2_added = {d for d, v in r2.items() if d in listed}
if "--from" in sys.argv:                      # only the other stores of these shops (e.g. the owner's OG winners)
    r2_added = set(json.load(open(sys.argv[sys.argv.index("--from") + 1]))) & listed
# proven = same competitor as a proven shop, following "Other stores" links until nothing new
P = proven | pother; grow = True
while grow:
    new = {x for d in P if d in links for x in links[d]} - P
    grow = bool(new); P |= new
json.dump(sorted(P - proven), open(C + "proven_other.json", "w"))
done = set(r2)
for f in glob.glob(C + "bulk_state*.json"): done |= set(json.load(open(f))["done"])
for f in glob.glob(C + "*state*.json"):          # every shop checked in any earlier round
    try: done |= set(json.load(open(f))["done"])
    except Exception: pass
other = list(dict.fromkeys(x for d in sorted(r2_added) for x in sorted(links[d])))
todo = [d for d in other if d and "." in d and d not in listed and d not in OWN and d not in done]
print(f"round-2 shops in sheet {len(r2_added)}, their other stores {len(set(other))} -> {len(todo)} to check; "
      f"{sum(d in P for d in todo)} of those are proven; proven_other now {len(P - proven)}")
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "round3"
for k in range(3): json.dump(todo[k::3], open(f"{C}{out}_part{k}.json", "w"))
