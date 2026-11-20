"""Fills the "Proven competitor" column for every row of the Funnelish Competitors tab.
Proven: on the owner's proven lists (winning_funnels_seed.csv, or marked proven in the sheet), or an "Other stores"
shop of one of those, several links deep (sheet_state.py). Everything else: not proven."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rx import rx
from sheet_state import read_rows, proven_sets

rows = read_rows()
core, other = proven_sets(rows)
proven = core | other
h = rows[0]; pc = h.index("Proven competitor")
out = []
for r in rows[1:]:
    if not r or not r[0]: continue
    d = r[0].split()[0].lower()
    v = "Proven competitor" if d in proven else "Not proven competitor"
    if (r[pc] if len(r) > pc else "") != v: out.append({"Shop domain": d, "Proven competitor": v})
for i in range(0, len(out), 100): print(rx({"action": "comp_write", "rows": out[i:i + 100]}))
print(len(out), "rows set")
