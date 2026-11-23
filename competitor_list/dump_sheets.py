"""Copies the research tabs of both spreadsheets into data/competitors/sheets/, so new shops get the full "Found in".
Not needed any more since find_shops (found_in.py); kept as a fallback: bulk_competitors.py uses these copies when they exist.

bulk_competitors.py writes in "Found in" every research tab that mentions a shop (sheets_index() in
build_competitors.py). It looks in these copies, and data/ only lives in the session that made it, so
run_chain.sh runs this first when the folder is empty. Reads only: nothing in the sheets is changed.

The tabs are read through the Auto PR receiver (AUTO_PR_URL, actions "tabs" and "read_tab"), which can open both
spreadsheets: "main" (Product & Creative Research) and "tracker" (Creative_Research_Tracker_Official).
Every visible tab is copied, except "Auto PR" (our own output) and tabs with no data. Large tabs are read in parts.

Usage: python3 competitor_list/dump_sheets.py [--refresh]   (without --refresh, tabs copied today are kept)
"""
import datetime as dt, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "product_research"))  # keys.py
from keys import secret

OUT = Path("data/competitors/sheets")
SKIP = {"Auto PR"}
PART = 2000                                  # rows per request; halved when a request fails (6-minute limit)


def call(body, timeout=400):
    data = json.dumps(dict(body, secret=secret("AUTO_PR_SECRET"))).encode()
    for t in range(1, 5):
        try:
            req = urllib.request.Request(secret("AUTO_PR_URL"), data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out = json.loads(r.read().decode("utf8"))
            if out.get("ok") is False: raise RuntimeError(out.get("error"))
            return out
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as e:
            if t == 4: raise RuntimeError(f"receiver {body.get('action')}: {e}") from None
            print(f"  {body.get('action')}: try {t} failed ({str(e)[:80]}), again in {20 * t} s", flush=True)
            time.sleep(20 * t)


def read_tab(book, tab, last):
    rows, start, n = [], 1, PART
    while start <= last:
        try:
            got = call({"action": "read_tab", "book": book, "tab": tab, "start": start, "n": n})["rows"]
        except RuntimeError:
            if n <= 125: raise
            n //= 2; print(f"  {tab}: smaller parts ({n} rows)", flush=True); continue
        if not got: break
        rows += got; start += len(got)
        print(f"  {tab}: {len(rows)}/{last} rows", flush=True)
    return rows


def main():
    refresh = "--refresh" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    for book in ("main", "tracker"):
        for t in call({"action": "tabs", "book": book})["tabs"]:
            name = t["name"]
            if t.get("hidden") or name in SKIP or t["rows"] < 2: continue
            f = OUT / (book + "__" + re.sub(r"[^\w-]+", "_", name.strip()) + ".json")
            if f.exists() and not refresh and json.load(open(f)).get("date") == today:
                print(f"{book} / {name}: copied today already", flush=True); continue
            t0 = time.time()
            rows = read_tab(book, name, t["rows"])
            f.write_text(json.dumps({"book": book, "tab": name, "date": today, "rows": rows}, ensure_ascii=True))
            print(f"{book} / {name}: {len(rows)} rows ({time.time() - t0:.0f} s)", flush=True)
    print("done:", len(list(OUT.glob("*.json"))), "tabs in", OUT)


if __name__ == "__main__":
    main()
