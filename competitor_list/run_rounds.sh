#!/bin/bash
# Wait for round 1, then run round 2 (3 parts in parallel). Stops before following round-2 shops' other stores.
cd "$(dirname "$0")/.."   # repo root: data/ is there
while pgrep -f "bulk_competitors.py data/competitors/proven_part" >/dev/null; do sleep 30; done
python3 -u competitor_list/round2.py
echo '[]' > data/competitors/empty.json
for k in 0 1 2; do
  [ -f data/competitors/r2_state$k.json ] || echo '{"done": {}}' > data/competitors/r2_state$k.json
  python3 -u competitor_list/bulk_competitors.py data/competitors/empty.json --discover data/competitors/round2_part$k.json \
    --state=data/competitors/r2_state$k.json > data/competitors/r2_$k.log 2>&1 &
done
wait
echo "round 2 finished"
