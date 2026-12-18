#!/bin/zsh
# Waits for 22:00, checks free memory, runs the plumbing gate, then the full 40-run agent test. Night window rule: go hard but do not crash macOS.
cd "$(dirname "$0")" || exit 1
while [[ $(date +%H) -lt 22 && $(date +%H) -ge 7 ]]; do sleep 60; done
for i in {1..12}; do
  free=$(memory_pressure | awk '/free percentage/ {gsub("%","",$5); print $5}')
  [[ ${free:-0} -ge 40 ]] && break; echo "$(date +%T) free memory ${free}%, waiting"; sleep 300
done
[[ ${free:-0} -ge 40 ]] || { echo "ABORT: free memory ${free}% after an hour"; exit 2; }
echo "$(date +%T) start, free ${free}%, swap $(sysctl -n vm.swapusage)"
rm -f results/agent3-plumbing.json
.venv/bin/python agent3.py 1 plumbing || exit 3
.venv/bin/python - <<'PY' || { echo "ABORT: plumbing gate failed"; exit 4; }
import json, sys
r = json.load(open("results/agent3-plumbing.json"))
bad = [(q["mill"], q["version"]) for q in r if q["run"].get("truncated") or None in q["findings"].values()]
print("plumbing", [(q["mill"], q["version"], list(q["findings"].values())) for q in r]); sys.exit(1 if bad else 0)
PY
.venv/bin/python agent3.py 10 && echo "$(date +%T) DONE"
