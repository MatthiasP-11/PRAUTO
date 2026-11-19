#!/bin/bash
# Keeps following "Other stores" round after round (owner's OK, 2026-11-19) until a round finds no new shops.
# Round N checks the other stores of the shops from round N-1; progress is in r$((N+1))_state{k}.json,
# so this can be started again after a container restart.
cd "$(dirname "$0")"
C=data/competitors
while pgrep -f run_round4.sh >/dev/null; do sleep 60; done
N=5
while true; do
  P=$((N-1))
  python3 - "$P" <<'PY'
import json, sys
p = int(sys.argv[1]); d = []
for k in range(3):
    try: d += list(json.load(open(f"data/competitors/r{p+1}_state{k}.json"))["done"])
    except FileNotFoundError: pass
json.dump(d, open(f"data/competitors/round{p}_shops.json", "w"))
PY
  [ -f $C/round${N}_part0.json ] || python3 round3.py --from $C/round${P}_shops.json --out round$N
  T=$(python3 -c "import json;print(sum(len(json.load(open('$C/round${N}_part%d.json'%k))) for k in range(3)))")
  echo "round $N: $T to check"
  [ "$T" -eq 0 ] && break
  for k in 0 1 2; do
    python3 -u bulk_competitors.py $C/empty.json --discover $C/round${N}_part$k.json \
      --state=$C/r$((N+1))_state$k.json >> $C/r$((N+1))_$k.log 2>&1 &
  done
  wait
  python3 -u fill_proven.py
  echo "round $N finished"
  N=$((N+1))
done
echo "chain finished"
