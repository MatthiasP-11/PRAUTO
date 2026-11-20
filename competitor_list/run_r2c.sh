#!/bin/bash
# Round 2 with the DNS / parked-domain rule (continues from the saved states), plus a recheck of the rows marked
# "Not Funnelish" or "Probably not" under the old rule and the shops the owner named; then fills "Proven competitor".
cd "$(dirname "$0")/.."   # repo root: data/ is there
[ -f data/competitors/recheck_state.json ] || echo '{"done": {}}' > data/competitors/recheck_state.json
python3 -u competitor_list/bulk_competitors.py data/competitors/recheck_proven.json --state=data/competitors/recheck_state.json \
  >> data/competitors/recheck.log 2>&1 &
for k in 0 1 2; do
  python3 -u competitor_list/bulk_competitors.py data/competitors/empty.json --discover data/competitors/round2_part$k.json \
    --state=data/competitors/r2_state$k.json >> data/competitors/r2_$k.log 2>&1 &
done
wait
python3 -u competitor_list/fill_proven.py
echo "round 2 finished"
