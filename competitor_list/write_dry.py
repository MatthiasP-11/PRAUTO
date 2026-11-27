"""Write the results of a dry run (bulk_competitors.py --dry-run=FILE) to the sheet, after the owner's OK.

Rows to add: "Found in" is filled now (receiver step find_shops) and the row goes to the tab through comp_write,
which never overwrites a filled "Added on" or a row already in the tab. Shops left out go to not_listed.jsonl.
Then fill_proven.py and fill_added_tier.py --write keep "Proven competitor" and "Tier" right.
--funnelish-only: only "Funnelish confirmed" and "Probably Funnelish" rows go in; the rest are recorded as left out
(owner, 27 Nov, round 2: the non-Funnelish other stores were mostly big stores).
Usage: python3 competitor_list/write_dry.py data/competitors/rc2_dry.jsonl          (shows what it would do)
       python3 competitor_list/write_dry.py data/competitors/rc2_dry.jsonl --write [--funnelish-only]
"""
import json, sys, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from rx import rx
from found_in import found_in
from sheet_state import note_not_listed, read_rows, listed

TODAY = dt.date.today().isoformat()
FUN = ("Funnelish confirmed", "Probably Funnelish (can't check)")


def main():
    res = {}
    for l in open(sys.argv[1]):
        if l.strip():
            d = json.loads(l); res[d["domain"]] = d          # the last result of a shop counts
    add = [d for d in res.values() if d["row"] and d["decision"] != "update"]
    out = [d for d in res.values() if not d["row"]]
    have = set(listed(read_rows()))
    add = [d for d in add if d["domain"] not in have]
    if "--funnelish-only" in sys.argv:
        out += [{**d, "decision": f"left out: {d['row'].get('Status')} (owner, {TODAY}: Funnelish only)"}
                for d in add if d["row"].get("Status") not in FUN]
        add = [d for d in add if d["row"].get("Status") in FUN]
    print(f"{len(add)} rows to add, {len(out)} shops to record as left out")
    if "--write" not in sys.argv: return
    for d in add:
        r = d["row"]
        found = found_in([d["domain"]]).get(d["domain"], [])
        r["Found in"] = ", ".join(found + ["Adheart"])
        r["Added on"] = TODAY
        print(d["domain"], rx({"action": "comp_write", "rows": [r]}), flush=True)
    for d in out: note_not_listed(d["domain"], d["decision"])
    print("done; now run fill_proven.py and fill_added_tier.py --write")


if __name__ == "__main__":
    main()
