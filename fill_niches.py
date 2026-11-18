"""Fills "Main niches" from the ad texts (niche.py) for rows of the Funnelish Competitors tab.
Leaves the hand-checked first test rows alone, and the rows in data/competitors/recheck_proven.json
(the recheck writes their niches itself)."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "/tmp/claude-0/-home-user-PRAUTO/330fae8b-0d82-54bc-8b2f-e197d555e61d/scratchpad")
from rx import rx
from adheart import shop_ads
from niche import niches
from bulk_competitors import product_name, link, root, host_of
HAND = {"selure.de", "besque.co", "oylani.com", "evolve-paris.fr", "treduce.com", "lavira-shop.com", "morgeskin.com",
        "helior-france.com", "getnuvie.com"}
skip = HAND | set(json.load(open("data/competitors/recheck_proven.json")))
rows = rx({"action": "read_tab", "book": "main", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
todo = [x[0].split()[0].lower() for x in rows[1:] if x and x[0] and x[0].split()[0].lower() not in skip]
print(len(todo), "rows", flush=True)
def one(D):
    try:
        ads = [a for a in shop_ads(D) if root(host_of(link(a).get("uri", ""))) == D]
        return D, niches(ads, lambda a: product_name(link(a).get("uri", "").split("?")[0]))
    except Exception as e:
        print(D, "failed", str(e)[:80], flush=True); return D, None
buf = []
with ThreadPoolExecutor(3) as ex:
    for D, n in ex.map(one, todo):
        if n is None: continue
        print(D, "->", n, flush=True); buf.append({"Shop domain": D, "Main niches": n})
        if len(buf) >= 20: print(rx({"action": "comp_write", "rows": buf}), flush=True); buf = []
if buf: print(rx({"action": "comp_write", "rows": buf}), flush=True)
print("niches finished", flush=True)
