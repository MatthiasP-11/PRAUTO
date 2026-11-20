#!/bin/bash
# Recheck with the DNS proof rule (old "Not Funnelish"/"Probably not" rows + new shops from the winning-funnels page),
export COMP_URL="${COMP_URL:-https://script.google.com/macros/s/AKfycbzHzvWGRglO9WsgNuKs0TKlYdlsOnBhGMRLUiR2mTN1YwYMY4G0Bo_S8YWUfb2zZR6h4A/exec}"
# fill "Main niches" for the other rows, then the "Proven competitor" column. Round 2 waits for the owner.
cd "$(dirname "$0")/.."   # repo root: data/ is there
for k in 0 1 2; do
  python3 -u competitor_list/bulk_competitors.py data/competitors/recheck_part$k.json --state=data/competitors/recheck_state$k.json \
    > data/competitors/recheck$k.log 2>&1 &
done
wait
python3 -u competitor_list/fill_proven.py
echo "recheck finished"
