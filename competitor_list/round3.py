"""Round 3 of the competitor list ("Following other stores"): the "Other stores" of the shops added in round 2,
that aren't in the sheet or checked yet. Which shops are proven and which were checked before comes from the
sheet and not_listed.jsonl (sheet_state.py), so it also works in a new session. Writes round3_part{0,1,2}.json.
Options: --from shops.json (follow only these shops; a missing file means every shop in the sheet),
--out name (writes name_part{k}.json)."""
import json, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_competitors import OWN
from sheet_state import read_rows, listed as listed_rows, other_stores, proven_sets, checked

C = "data/competitors/"
os.makedirs(C, exist_ok=True)
rows = read_rows()
links = {d: other_stores(r) for d, r in listed_rows(rows).items()}
listed = set(links)
r2 = {}
for f in glob.glob(C + "r3_state*.json"): r2.update(json.load(open(f))["done"])
r2_added = {d for d, v in r2.items() if d in listed}
if "--from" in sys.argv:                      # only the other stores of these shops (e.g. the owner's OG winners)
    f = sys.argv[sys.argv.index("--from") + 1]
    r2_added = set(json.load(open(f))) & listed if os.path.exists(f) else set(listed)
# proven = same competitor as a proven shop, following "Other stores" links until nothing new
proven, pother = proven_sets(rows)
P = proven | pother
done = set(r2) | checked(rows)                  # every shop in the sheet, in not_listed.jsonl or an old state file
other = list(dict.fromkeys(x for d in sorted(r2_added) for x in sorted(links[d])))
todo = [d for d in other if d and "." in d and d not in listed and d not in OWN and d not in done]
print(f"round-2 shops in sheet {len(r2_added)}, their other stores {len(set(other))} -> {len(todo)} to check; "
      f"{sum(d in P for d in todo)} of those are proven; proven_other now {len(P - proven)}")
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "round3"
for k in range(3): json.dump(todo[k::3], open(f"{C}{out}_part{k}.json", "w"))
