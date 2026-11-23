#!/bin/bash
# Follows "Other stores" ONE round at a time. Owner's rule (2026-11-20): every next round needs the owner's go, so
# this stops after ROUNDS rounds (default 1; ROUNDS=2 ./run_chain.sh only when the owner asked for more).
# Round N checks the other stores of the shops from round N-1 (round 1: of every shop in the sheet, file
# rc0_shops.json; when it is missing, every shop in the sheet). Progress is in rc{N}_state{k}.json, so this can be
# started again after a container restart. In a new session (no data/ folder) it starts again from round 1: shops
# already in the sheet or in competitor_list/not_listed.jsonl are not checked again (sheet_state.py).
# After a run, commit and push competitor_list/not_listed.jsonl, or the next session checks those shops again.
cd "$(dirname "$0")/.."   # repo root: data/ is there
C=data/competitors
mkdir -p $C
N=1
ROUNDS=${ROUNDS:-1}
while [ "$N" -le "$ROUNDS" ]; do
  P=$((N-1))
  if [ "$P" -gt 0 ]; then
    python3 - "$P" <<'PY'
import json, sys
p = int(sys.argv[1]); d = []
for k in range(3):
    try: d += list(json.load(open(f"data/competitors/rc{p}_state{k}.json"))["done"])
    except FileNotFoundError: pass
json.dump(d, open(f"data/competitors/rc{p}_shops.json", "w"))
PY
  fi
  [ -f $C/rc${N}_part0.json ] || python3 competitor_list/round3.py --from $C/rc${P}_shops.json --out rc$N
  T=$(python3 -c "import json;print(sum(len(json.load(open('$C/rc${N}_part%d.json'%k))) for k in range(3)))")
  echo "round $N: $T to check"
  [ "$T" -eq 0 ] && break
  for k in 0 1 2; do
    python3 -u competitor_list/bulk_competitors.py $C/empty.json --discover $C/rc${N}_part$k.json \
      --state=$C/rc${N}_state$k.json >> $C/rc${N}_$k.log 2>&1 &
  done
  wait
  python3 -u competitor_list/fill_proven.py
  python3 -u competitor_list/fill_added_tier.py --write   # Tier follows the new "Proven competitor" values
  echo "round $N finished"
  N=$((N+1))
done
echo "chain stopped after $((N-1)) round(s); ask the owner before the next one. Now commit and push competitor_list/not_listed.jsonl"
