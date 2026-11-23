"""Which research tabs mention a shop, for the "Found in" column, without copying the tabs.

Asks the Auto PR receiver (AUTO_PR_URL, action "find_shops", version 10 or later), which searches both
spreadsheets (Product & Creative Research and Creative_Research_Tracker_Official) with the sheet's own search.
Tab names are the same as in "Found in" ("Tracker: " in front of tracker tabs). Reads only.

bulk_competitors.py uses this when there are no copies of the research tabs in data/competitors/sheets/.
Usage (test): python3 competitor_list/found_in.py shop.com other.com
"""
import json, sys, time, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "product_research"))  # keys.py
from keys import secret


def _call(domains, timeout=400):
    body = json.dumps({"action": "find_shops", "domains": domains, "secret": secret("AUTO_PR_SECRET")}).encode()
    for t in range(1, 5):
        try:
            req = urllib.request.Request(secret("AUTO_PR_URL"), data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out = json.loads(r.read().decode("utf8"))
            if out.get("ok") is False: raise RuntimeError(out.get("error"))
            if "found" not in out:
                raise RuntimeError("the receiver has no find_shops step yet: the owner must publish version 10")
            return out
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as e:
            if t == 4: raise RuntimeError(f"receiver find_shops: {e}") from None
            time.sleep(20 * t)


def found_in(domains):
    """{domain: [tab, ...]} for every domain (empty list when no research tab mentions it)."""
    todo, found = [d.lower().strip() for d in domains if d.strip()], {}
    while todo:
        out = _call(todo)
        found.update(out["found"])
        if len(out["left"]) >= len(todo): raise RuntimeError("receiver find_shops made no progress")
        todo = out["left"]
    return found


if __name__ == "__main__":
    t0 = time.time()
    for d, tabs in found_in(sys.argv[1:]).items():
        print(f"{d}: {', '.join(tabs) or '(no research tab)'}")
    print(f"{time.time() - t0:.0f} s")
