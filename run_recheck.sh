#!/bin/bash
# Recheck with the DNS proof rule (old "Not Funnelish"/"Probably not" rows + new shops from the winning-funnels page),
# fill "Main niches" for the other rows, then the "Proven competitor" column. Round 2 waits for the owner.
cd "$(dirname "$0")"
for k in 0 1 2; do
  python3 -u bulk_competitors.py data/competitors/recheck_part$k.json --state=data/competitors/recheck_state$k.json \
    > data/competitors/recheck$k.log 2>&1 &
done
python3 -u fill_niches.py > data/competitors/niches.log 2>&1 &
wait
python3 -u fill_proven.py
echo "recheck finished"
