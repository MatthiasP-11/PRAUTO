"""One-off: the first recheck (2026-11-18) turned many "Not Funnelish" rows into "Probably Funnelish" because it
counted any site without Shopify/Heyflow as "can't check" (temu.com, wyo.gov ...). Re-decide those rows with the
tighter rule; rows that are "Not Funnelish" again get their old status back and the recheck sentence removed."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "/tmp/claude-0/-home-user-PRAUTO/330fae8b-0d82-54bc-8b2f-e197d555e61d/scratchpad")
from rx import rx
from bulk_competitors import profile, decide, TODAY
B = "data/competitors/"
changed = {d: v for k in range(3) for d, v in json.load(open(f"{B}recheck_state{k}.json"))["done"].items() if "status changed" in v}
rows = rx({"action": "read_tab", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]; h = rows[0]
cur = {r[0].split()[0].lower(): dict(zip(h, r)) for r in rows[1:] if r and r[0]}
SENT = re.compile(r"\s*Rechecked 2026-11-18: status changed from \"Not Funnelish\"[^.]*?\)(; activity changed[^.]*)?\.")
def one(D):
    try: P = profile(D)
    except Exception as e: return D, None, str(e)[:80]
    return D, decide(P)[0], P
out = []
with ThreadPoolExecutor(3) as ex:
    for D, status, P in ex.map(one, [d for d in changed if d in cur]):
        if status is None: print(D, "failed", P, flush=True); continue
        row = cur[D]; notes = SENT.sub("", row.get("Notes", "")).strip()
        if status == row["Status"]: print(D, "keeps", status, flush=True); continue
        upd = {"Shop domain": D, "Status": status, "Notes": notes}
        if status != "Not Funnelish":
            upd["Notes"] = (notes + f" Rechecked {TODAY}: status changed from \"Not Funnelish\" to \"{status}\".").strip()
        print(D, row["Status"], "->", status, flush=True); out.append(upd)
        if len(out) >= 5: print(rx({"action": "comp_write", "rows": out}), flush=True); out = []
if out: print(rx({"action": "comp_write", "rows": out}), flush=True)
print("fix finished", flush=True)
