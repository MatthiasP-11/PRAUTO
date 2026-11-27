#!/bin/sh
# Flow C: searches the competitor list in small batches, back to back (owner, 27 Nov: 10 shops at a time, so strong
# products show up early). Each batch: pull_ads -> check_ads -> check_funnels -> build_candidates, then its
# activity-log lines are written (so the next batch picks the next shops). No result rows are written: rows go to
# the sheet only when the owner wants them, sorted by Ad 1 reach (rule 5b).
#   nohup ad_library_research/run_batches.sh [batches=10] [shops=10] [tiers=ABC] >> data/ad_library/batches.log 2>&1 &
# One line per finished batch in data/ad_library/batches.log ("BATCH <run id> done: ...").
# Run from the repo root. Stop it with: pkill -f run_batches.sh
N=${1:-10}; SHOPS=${2:-10}; TIERS=${3:-ABC}
i=1
while [ "$i" -le "$N" ]; do
  R="C-$(date +%Y-%m-%d)-b$(date +%H%M)"
  D="data/ad_library/$R"; mkdir -p "$D"
  echo "BATCH $R start ($SHOPS shops, tiers $TIERS) $(date '+%H:%M')"
  python3 -u ad_library_research/pull_ads.py --run-id "$R" --tier "$TIERS" --shops "$SHOPS" > "$D/pull.log" 2>&1
  if ! grep -q '"shops": [1-9]' "$D/pull.log"; then
    echo "BATCH $R: no shops left to search in tiers $TIERS, stopping"; break
  fi
  python3 -u ad_library_research/check_ads.py --run-id "$R" --fillers --adheart-only > "$D/check.log" 2>&1 &&
  python3 -u ad_library_research/check_funnels.py --run-id "$R" > "$D/funnels.log" 2>&1 &&
  python3 -u ad_library_research/build_candidates.py --run-id "$R" > "$D/candidates.log" 2>&1
  python3 -u ad_library_research/write_rows.py --run-id "$R" --log-only --write > "$D/log_write.log" 2>&1
  echo "BATCH $R done: $(head -1 "$D/candidates.log" 2>/dev/null) $(date '+%H:%M')"
  i=$((i + 1))
done
echo "BATCHES finished $(date '+%H:%M')"
