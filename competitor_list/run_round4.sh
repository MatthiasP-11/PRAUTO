#!/bin/bash
# Round 4: the other stores of round-3 shops (list from round3.py --from round3_shops.json --out round4). Safe to start again after a
# container restart: each part keeps its progress in r5_state{k}.json.
cd "$(dirname "$0")/.."   # repo root: data/ is there
for k in 0 1 2; do
  python3 -u competitor_list/bulk_competitors.py data/competitors/empty.json --discover data/competitors/round4_part$k.json \
    --state=data/competitors/r5_state$k.json >> data/competitors/r5_$k.log 2>&1 &
done
wait
python3 -u competitor_list/fill_proven.py
echo "round 4 finished"
