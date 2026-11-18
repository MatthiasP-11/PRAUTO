"""Fills the "Proven competitor" column for every row of the Funnelish Competitors tab.
Proven: on the owner's proven lists, or an "Other stores" shop of one of those. Everything else: not proven."""
import json, sys
sys.path.insert(0, "/tmp/claude-0/-home-user-PRAUTO/330fae8b-0d82-54bc-8b2f-e197d555e61d/scratchpad")
from rx import rx
proven = set(json.load(open("data/competitors/proven_domains.json"))) | set(json.load(open("data/competitors/proven_other.json")))
rows = rx({"action": "read_tab", "book": "main", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
h = rows[0]; pc = h.index("Proven competitor")
out = []
for r in rows[1:]:
    if not r or not r[0]: continue
    d = r[0].split()[0].lower()
    v = "Proven competitor" if d in proven else "Not proven competitor"
    if (r[pc] if len(r) > pc else "") != v: out.append({"Shop domain": d, "Proven competitor": v})
for i in range(0, len(out), 100): print(rx({"action": "comp_write", "rows": out[i:i + 100]}))
print(len(out), "rows set")
