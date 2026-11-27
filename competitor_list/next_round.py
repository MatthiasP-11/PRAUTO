"""Next round of "Following other stores", Funnelish first (owner, 27 Nov).

Only the other stores of Funnelish shops are followed (Status "Funnelish confirmed" or "Probably Funnelish"), not
the other stores of every proven shop: those drifted into big stores, magazines and link sites. Then every
candidate gets a quick Funnelish test (quick_test.py) and the full check runs in this order:
  1. Funnelish confirmed with running ads (Adheart), 2. Funnelish confirmed, 3. probably Funnelish,
  4. the rest (not Funnelish but other stores of a Funnelish shop; listed only when proven, as before).
Shops in the sheet, in not_listed.jsonl, junk addresses and the owner's own shops are skipped.
Usage: python3 competitor_list/next_round.py --from shops.json --out rc2
  --from: follow only these shops (default: every Funnelish shop in the sheet). Writes data/competitors/<out>_cands.json.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_competitors import OWN
from sheet_state import read_rows, listed as listed_rows, other_stores, proven_sets, checked
from junk import is_junk

FUN = ("Funnelish confirmed", "Probably Funnelish (can't check)")
C = "data/competitors/"


def main():
    rows = read_rows()
    L = listed_rows(rows)
    src = set(L)
    if "--from" in sys.argv:
        src = set(json.load(open(sys.argv[sys.argv.index("--from") + 1]))) & set(L)
    fun_src = sorted(d for d in src if L[d].get("Status") in FUN)
    proven, pother = proven_sets(rows)
    P = proven | pother
    done = checked(rows)
    seen, cands = set(), []
    for d in fun_src:
        for x in sorted(other_stores(L[d])):
            if x and "." in x and x not in L and x not in OWN and x not in done and x not in seen:
                seen.add(x)
                cands.append({"domain": x, "from": d, "from_status": L[d]["Status"], "proven": x in P, "junk": is_junk(x)})
    allother = {x for d in src for x in other_stores(L[d]) if x not in L and x not in done and x not in OWN}
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "next"
    keep = [c for c in cands if not c["junk"]]
    json.dump(keep, open(f"{C}{out}_cands.json", "w"), indent=0)
    print(f"shops followed: {len(src)}, of which Funnelish {len(fun_src)}; their other stores not checked yet: "
          f"{len(cands)} ({len(cands) - len(keep)} random-looking left out) -> {len(keep)} to test. "
          f"Following every shop instead would give {len(allother)}.")


if __name__ == "__main__":
    main()
