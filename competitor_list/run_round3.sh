#!/bin/bash
# Round 3: check the other stores of round-2 shops (list from round3.py). Safe to start again after a
# container restart: each part keeps its progress in r4_state{k}.json.
cd "$(dirname "$0")/.."   # repo root: data/ is there
for k in 0 1 2; do
  python3 -u competitor_list/bulk_competitors.py data/competitors/empty.json --discover data/competitors/round3_part$k.json \
    --state=data/competitors/r4_state$k.json >> data/competitors/r4_$k.log 2>&1 &
done
wait
python3 -u competitor_list/fill_proven.py
echo "round 3 finished"
