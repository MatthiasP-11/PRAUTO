#!/bin/bash
# Round 2 again with the "Proven competitor" rule (continues from the saved states), then fills that column for all rows.
cd "$(dirname "$0")/.."   # repo root: data/ is there
for k in 0 1 2; do
  python3 -u competitor_list/bulk_competitors.py data/competitors/empty.json --discover data/competitors/round2_part$k.json \
    --state=data/competitors/r2_state$k.json >> data/competitors/r2_$k.log 2>&1 &
done
wait
python3 -u competitor_list/fill_proven.py
echo "round 2 finished"
