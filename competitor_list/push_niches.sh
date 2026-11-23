#!/bin/bash
# Commits and pushes competitor_list/niche_proposal.json every 20 minutes while refill_niches.py runs, so a wiped
# cloud computer loses at most 20 minutes of work. Commits only that file. Stops when the run has finished.
cd "$(dirname "$0")/.."
F=competitor_list/niche_proposal.json
while true; do
  running=$(pgrep -f refill_niches.py)
  if ! git diff --quiet -- "$F" 2>/dev/null || [ -n "$(git ls-files --others -- "$F")" ]; then
    git add -- "$F" && git commit -q -m "Main niches proposal: $(python3 -c "import json;print(len(json.load(open('$F'))))") shops worked out" -- "$F" \
      && for i in 1 2 3 4; do git push -q origin HEAD && git push -q origin HEAD:main && break; sleep $((i*15)); done
  fi
  [ -z "$running" ] && break
  sleep 1200
done
