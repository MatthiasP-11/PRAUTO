"""Writes data/competitors/proven_other.json: the "Other stores" of shops on the owner's proven lists.
The owner counts these as proven competitors too (they share Facebook pages with a proven shop)."""
import json, sys
from rx import rx
proven = set(json.load(open("data/competitors/proven_domains.json")))
rows = rx({"action": "read_tab", "book": "main", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
h = rows[0]; oi = h.index("Other stores (same competitor)")
other = {x.strip().split()[0].lower() for r in rows[1:] if r and r[0] and r[0].split()[0].lower() in proven and len(r) > oi
         for x in r[oi].split(",") if x.strip()}
other -= proven
json.dump(sorted(other), open("data/competitors/proven_other.json", "w"))
print(len(other), "other stores of proven shops")
