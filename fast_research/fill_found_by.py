"""One-off (owner's OK, 5 Dec): fills the new "Found by" column with "Flow C" for every row that is in
"Ad Library Research" now and has it empty. Only that one column changes. Needs comp_receiver.gs version 11.
    python3 fast_research/fill_found_by.py [--write]
"""
import sys
sys.path.insert(0, "competitor_list")
from rx import rx

rows = rx({"action": "alr_rows"})["rows"]
todo = [r for r in rows if r.get("Row key") and not str(r.get("Found by", "")).strip()]
print(f"{len(rows)} rows, {len(todo)} to fill with 'Flow C'; without a Row key: {sum(1 for r in rows if not r.get('Row key'))}")
if "--write" in sys.argv:
    res = rx({"action": "alr_set_fields", "rows": [{"Row key": r["Row key"], "fields": {"Found by": "Flow C"}} for r in todo]})
    print({k: res.get(k) for k in ("set", "not_found", "skipped_fields")})
