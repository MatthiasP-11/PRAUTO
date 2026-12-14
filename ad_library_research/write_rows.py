"""Flow C, build step 8: writes a run's finished rows and its activity-log lines to the sheet (PLAN.md section 5,
steps 11-12), through comp_receiver.gs (version 3).

Input, in data/ad_library/<run id>/:
  rows.json   the judged rows: a list of {<"Ad Library Research" column>: value, ..., "ads": [{link, active_since,
              reach}, ...]} (best ad first; at most 6). "Row key" is required; a row whose key is already in the tab
              is skipped by the receiver, so a resend is safe. Every row needs "_image_checked": true
              (product_image.py: the product picture was checked by eye; owner, 27 Nov).
  pages.json  one line per page checked (made by pull_ads.py). "Rows written" is filled in here per shop.

Dry run by default: shows what would be written and writes nothing. --write sends the rows (alr_append) and the
log lines (log_append; a line with the same Run ID and page ID is never added twice).
    python3 ad_library_research/write_rows.py --run-id C-2026-11-24-1 [--write] [--rows-only | --log-only]
"""
import json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "competitor_list"))
from rx import rx                                      # noqa: E402

N_ADS = 6


def sheet_row(r):
    out = {k: v for k, v in r.items() if k != "ads" and not k.startswith("_")}
    for i, ad in enumerate((r.get("ads") or [])[:N_ADS], 1):
        out[f"Ad {i}"] = ad.get("link", "")
        out[f"Ad {i}: active since"] = ad.get("active_since", "")
        out[f"Ad {i}: reach"] = ad.get("reach") or ""     # full number: the tab's format shows it as "225k" by itself
        if i == 1:
            out["Ad 1: started on"] = ad.get("started_on", "")   # owner, 25 Nov (receiver version 6)
    return out


def main():
    a = sys.argv[1:]
    run_id = a[a.index("--run-id") + 1] if "--run-id" in a else sys.exit(__doc__)
    write = "--write" in a
    d = ROOT / "data" / "ad_library" / run_id
    rows = json.loads((d / "rows.json").read_text()) if (d / "rows.json").exists() else []
    pages = json.loads((d / "pages.json").read_text()) if (d / "pages.json").exists() else []
    missing = [i for i, r in enumerate(rows, 1) if not r.get("Row key")]
    if missing:
        sys.exit(f"rows without a Row key: {missing}")
    keys = Counter(r["Row key"] for r in rows)
    if any(v > 1 for v in keys.values()):
        sys.exit(f"Row key used twice: {[k for k, v in keys.items() if v > 1]}")
    short = [r.get("Product name") for r in rows if len(r.get("ads") or []) < 5]
    if short:                                           # owner, 25 Nov: a row without 5 good ads is dropped
        sys.exit(f"rows with fewer than 5 ads (drop them): {short}")
    unchecked = [r.get("Product name") for r in rows if not r.get("_image_checked")]
    if unchecked:                                       # owner, 27 Nov: the product picture is checked by eye first
        sys.exit(f"rows whose product picture wasn't checked (run product_image.py): {unchecked}")
    # owner, 14 Dec: a SKU always names our funnel version too (CHP421_ADV, CHP749_LIS, CHP112_ADV3, CHP669_PP)
    no_ver = [f"{r.get('Product name')} ({r.get('SKU')})" for r in rows
              if str(r.get("SKU") or "").strip() and not re.fullmatch(r"[A-Z]{3}\d+_(ADV|LIS|PP)\d*", str(r["SKU"]).strip())]
    if no_ver:
        sys.exit(f"SKU without the funnel version (ADV / LIS / PP and its number; quotation/funnel_version.py): {no_ver}")
    starts = {}                                         # Ad 1's start date when rows.json doesn't carry it
    for f in (ROOT / "data" / "ad_library").glob("*/checked.jsonl"):
        for line in open(f):
            x = json.loads(line); starts[x["ad_id"]] = x.get("start", "")
    for r in rows:
        ads = r.get("ads") or []
        m = re.search(r"(?:id=|/s_)(\d{8,})", ads[0].get("link", "")) if ads else None
        if ads and not ads[0].get("started_on") and m:
            ads[0]["started_on"] = starts.get(m.group(1), "")
    # rule 5b (owner, 27 Nov): the rows of a run are ordered by Ad 1's reach, highest first
    rows.sort(key=lambda r: -((r.get("ads") or [{}])[0].get("reach") or 0))
    per_shop = Counter(r.get("Competitor domain", "") for r in rows)
    for p in pages:                                    # rows written for this shop, on the shop's first page only
        p["Rows written"] = per_shop.pop(p["Shop domain"], 0) if p["Shop domain"] in per_shop else 0
    print(f"{run_id}: {len(rows)} rows, {len(pages)} log lines")
    for i, r in enumerate(rows, 1):
        ads = r.get("ads") or []
        print(f"  {i:2}. {r.get('Product name', '?')} | {r.get('Competitor domain', '?')} | {r.get('Kind', '?')} "
              f"{r.get('Market(s)', '')} | {r.get('Competitor price', '')} | {len(ads)} ads, Ad 1 "
              f"{ads[0].get('active_since', '?') if ads else '?'} days / {ads[0].get('reach', 0) if ads else 0:,} reach")
    if not write:
        print("dry run: nothing written (add --write)")
        return
    if "--log-only" not in a and rows:
        res = rx({"action": "alr_append", "run_id": run_id, "rows": [sheet_row(r) for r in rows]})
        print("rows:", {k: res.get(k) for k in ("appended", "skipped", "first_row")})
    if "--rows-only" not in a and pages:
        for i in range(0, len(pages), 200):
            res = rx({"action": "log_append", "rows": pages[i:i + 200]})
            print("log:", {k: res.get(k) for k in ("appended", "skipped", "rows")})


if __name__ == "__main__":
    main()
