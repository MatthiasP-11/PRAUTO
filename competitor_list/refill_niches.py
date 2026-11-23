"""Fills "Main niches" again from the ad texts (niche.py) for rows where it is empty or holds Adheart's words
("ecomm", "nutra", "novel"), which the owner does not want (CLAUDE.md, "Main niches").

Step 1 (default, writes nothing): works the new value out for each such row and saves the proposal to
competitor_list/niche_proposal.json (committed, so a new session carries on from it), one line per shop, so the owner can see the list first.
Step 2 (only after the owner's OK): --write sends the saved proposal (only rows with a new, non-empty value).
    python3 competitor_list/refill_niches.py            # proposal
    python3 competitor_list/refill_niches.py --write    # write the saved proposal
A stopped run (restart, wiped computer, new session) is started again with the first command: shops already in the
proposal are skipped. While it runs, competitor_list/push_niches.sh commits and pushes the proposal every 20 minutes.
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rx import rx
from sheet_state import read_rows, listed
from adheart import shop_ads
from niche import niches
from bulk_competitors import product_name, link, root, host_of

REPO = Path(__file__).resolve().parent / "niche_proposal.json"   # in the repo: push_niches.sh copies the work file here
OUT = Path("data/competitors/niche_proposal.json")                 # work file, saved after every shop (not committed)
BAD = re.compile(r"\b(ecomm|nutra|novel)\b", re.I)


def one(item):
    d, old = item
    try:
        ads = [a for a in shop_ads(d) if root(host_of(link(a).get("uri", ""))) == d]
        new = niches(ads, lambda a: product_name(link(a).get("uri", "").split("?")[0]))
        return {"shop": d, "old": old, "new": new or "", "ads": len(ads)}
    except Exception as e:
        return {"shop": d, "old": old, "new": "", "error": str(e)[:120]}


def main():
    if "--write" in sys.argv:
        prop = json.loads((OUT if OUT.exists() else REPO).read_text())
        rows = [{"Shop domain": p["shop"], "Main niches": p["new"]} for p in prop if p["new"] and p["new"] != p["old"]]
        for i in range(0, len(rows), 50):
            print(rx({"action": "comp_write", "rows": rows[i:i + 50]}), flush=True)
        print(len(rows), "rows written")
        return
    L = listed(read_rows())
    todo = [(d, r.get("Main niches") or "") for d, r in L.items()
            if not (r.get("Main niches") or "").strip() or BAD.search(r.get("Main niches") or "")]
    src = OUT if OUT.exists() and (not REPO.exists() or OUT.stat().st_size >= REPO.stat().st_size) else REPO
    done = {p["shop"]: p for p in json.loads(src.read_text())} if src.exists() else {}   # a new session carries on from the repo
    todo = [t for t in todo if t[0] not in done or done[t[0]].get("error")]
    print(len(todo), "rows to work out", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with ThreadPoolExecutor(3) as ex:
        for i, p in enumerate(ex.map(one, todo), 1):
            done[p["shop"]] = p
            print(f"{i}/{len(todo)} {p['shop']}: {p['old']!r} -> {p['new']!r}" + (f" ERROR {p['error']}" if p.get("error") else ""), flush=True)
            OUT.write_text(json.dumps(list(done.values()), indent=0, ensure_ascii=False))   # saved after every shop
    print(f"finished in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
