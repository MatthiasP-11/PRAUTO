#!/bin/bash
# Resume round 2 after a container restart: same parts and states, no new list.
cd "$(dirname "$0")/.."   # repo root: data/ is there
for k in 0 1 2; do
  python3 -u competitor_list/bulk_competitors.py data/competitors/empty.json --discover data/competitors/round2_part$k.json \
    --state=data/competitors/r3_state$k.json >> data/competitors/r3_$k.log 2>&1 &
done
wait
python3 -u competitor_list/fill_proven.py
echo "round 2 finished"
