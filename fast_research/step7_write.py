"""Step 7: writes Flow E's checked rows to "Ad Library Research" (comp_receiver.gs version 11: "Found by" column).
Input: data/fast/rows_<run id>.json, made from the hand check (each row needs "_image_checked"). Dry run by default.
    python3 fast_research/step7_write.py --run-id E-2026-12-05-1 [--write]
"""
import json, sys
from common import DATA, ROOT
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list")]
from write_rows import sheet_row
from rx import rx

a = sys.argv[1:]
run_id = a[a.index("--run-id") + 1]
rows = json.loads((DATA / f"rows_{run_id}.json").read_text())
assert all(r.get("_image_checked") for r in rows), "picture not checked"
assert all(len(r["ads"]) >= 5 for r in rows), "under 5 ads"
rows.sort(key=lambda r: -r["ads"][0]["reach"])          # rule 5b
for i, r in enumerate(rows, 1):
    print(f"{i}. {r['Product name']} | {r['Competitor domain']} | {r['Kind']} {r['SKU']} | {r['Competitor price']} | "
          f"{len(r['ads'])} ads, Ad 1 {r['ads'][0]['reach']:,}")
if "--write" in a:
    ping = rx({"action": "ping"})
    assert ping.get("version", 0) >= 11, f"receiver version {ping.get('version')}: publish version 11 first"
    print(rx({"action": "alr_setup"}))
    res = rx({"action": "alr_append", "run_id": run_id, "rows": [dict(sheet_row(r), **{"Found by": "Flow E: Faster Research"}) for r in rows]})
    print({k: res.get(k) for k in ("appended", "skipped", "first_row")})
else:
    print("dry run: nothing written (add --write)")
