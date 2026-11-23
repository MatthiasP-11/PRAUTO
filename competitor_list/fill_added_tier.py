"""Fills the "Added on" and "Tier" columns of the Funnelish Competitors tab (flow C plan, section 6).

  "Added on": the day a shop first came into the list. Only empty cells are filled, with the row's "Checked on"
              date (owner, 23 Nov: for the rows already in the list that is their first check). Never changed
              afterwards: the receiver refuses to overwrite a filled "Added on".
  "Tier":     A, B, C or D (tier.py), worked out again from Status, Proven competitor and Active.

Dry run by default: prints what would change and writes nothing. With --write it adds the two columns if they are
missing ("Added on" after "Checked on", "Tier" after "Proven competitor"), writes the changed cells in one write
per column (receiver step comp_set_col) and turns on the light colour for rows added in the last 7 days.
Run from the repo root:  python3 competitor_list/fill_added_tier.py [--write]
"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rx import rx
from sheet_state import read_rows, listed
from tier import row_tier

WRITE = "--write" in sys.argv


def main():
    rows = read_rows()
    L = listed(rows)
    header = rows[0]
    added, tiers = {}, {}
    for d, r in L.items():
        if not (r.get("Added on") or "").strip() and (r.get("Checked on") or "").strip():
            added[d] = r["Checked on"].strip()
        t = row_tier(r)
        if (r.get("Tier") or "").strip() != t:
            tiers[d] = t
    print(f"{len(L)} shops in the tab")
    print(f"Added on: {len(added)} empty cells to fill from \"Checked on\"", dict(Counter(added.values())))
    print(f"Tier: {len(tiers)} cells to set or change", dict(sorted(Counter(tiers.values()).items())))
    print("Tier of every shop:", dict(sorted(Counter(row_tier(r) for r in L.values()).items())))
    if not WRITE:
        print("dry run: nothing written (add --write)")
        return
    need = [c for c in ({"name": "Added on", "after": "Checked on", "width": 95},
                        {"name": "Tier", "after": "Proven competitor", "width": 50}) if c["name"] not in header]
    if need:
        print("columns:", rx({"action": "comp_add_cols", "cols": need}).get("added"))
        rx({"action": "comp_dropdown", "col": "Tier", "values": ["A", "B", "C", "D"]})
    if added:
        print("Added on:", rx({"action": "comp_set_col", "col": "Added on", "values": added, "only_empty": True}))
    if tiers:
        print("Tier:", rx({"action": "comp_set_col", "col": "Tier", "values": tiers}))
    print("colour:", rx({"action": "comp_new_colour", "days": 7}))


if __name__ == "__main__":
    main()
