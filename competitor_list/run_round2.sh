#!/bin/bash
# After the recheck: round 2 (other stores of proven shops, ClickUp, AdTruffle, GetHookd), 3 parts in parallel,
# then the "Proven competitor" column. Does not follow the other stores of round-2 shops.
cd "$(dirname "$0")/.."   # repo root: data/ is there
export COMP_URL="${COMP_URL:-https://script.google.com/macros/s/AKfycbzHzvWGRglO9WsgNuKs0TKlYdlsOnBhGMRLUiR2mTN1YwYMY4G0Bo_S8YWUfb2zZR6h4A/exec}"
while pgrep -f "run_recheck.sh|fix_recheck.py" >/dev/null; do sleep 30; done
python3 -u competitor_list/round2.py
for k in 0 1 2; do
  [ -f data/competitors/r3_state$k.json ] || echo '{"done": {}}' > data/competitors/r3_state$k.json
  python3 -u competitor_list/bulk_competitors.py data/competitors/empty.json --discover data/competitors/round2_part$k.json \
    --state=data/competitors/r3_state$k.json > data/competitors/r3_$k.log 2>&1 &
done
wait
python3 -u competitor_list/fill_proven.py
echo "round 2 finished"
