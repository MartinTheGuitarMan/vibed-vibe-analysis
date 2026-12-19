#!/bin/zsh
# Q4 rerun of the 40-run agent test (criteria: CRITERIA-q4.md). Waits for 22:00, gates on free memory, plumbing gate with a --cpu-moe fallback, hard stop 07:00.
cd "$(dirname "$0")" || exit 1
export VIBE_MODEL="$HOME/Models/qwen4-35b-a3b/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf" VIBE_TAG="-q4"
stamp() { while IFS= read -r l; do echo "$(date +%T) $l"; done; }
while [[ $(date +%H) -lt 22 && $(date +%H) -ge 7 ]]; do sleep 60; done
for i in {1..12}; do
  free=$(memory_pressure | awk '/free percentage/ {gsub("%","",$5); print $5}')
  [[ ${free:-0} -ge 40 ]] && break; echo "$(date +%T) free memory ${free}%, waiting"; sleep 300
done
[[ ${free:-0} -ge 40 ]] || { echo "ABORT: free memory ${free}% after an hour"; exit 2; }
echo "$(date +%T) start, free ${free}%, swap $(sysctl -n vm.swapusage)"
gate() { .venv/bin/python - <<'PY'
import json, sys
r = json.load(open("results/agent3-q4-plumbing.json"))
bad = [(q["mill"], q["version"]) for q in r if q["run"].get("truncated") or None in q["findings"].values()]
print("plumbing", [(q["mill"], q["version"], list(q["findings"].values())) for q in r]); sys.exit(1 if bad or len(r) < 4 else 0)
PY
}
ok=0
for extra in "" "--cpu-moe"; do
  export VIBE_EXTRA="$extra"; echo "$(date +%T) plumbing with flags: '${extra:-full GPU offload}'"
  rm -f results/agent3-q4-plumbing.json
  start=$SECONDS; .venv/bin/python agent3.py 1 plumbing 2>&1 | stamp; rc=${pipestatus[1]}
  echo "plumbing took $((SECONDS-start)) s, exit $rc"
  [[ $rc -eq 0 ]] && gate 2>&1 && { ok=1; break; }
  pkill -f "llama-server.*UD-IQ4_XS" 2>/dev/null; sleep 20
done
[[ $ok -eq 1 ]] || { echo "ABORT: Q4 plumbing failed with both flag sets (did not run on this Mac)"; exit 4; }
echo "$(date +%T) full run with flags: '${VIBE_EXTRA:-full GPU offload}'"
.venv/bin/python agent3.py 10 2>&1 | stamp &
runner=$!
while kill -0 $runner 2>/dev/null; do
  [[ $(date +%H) -ge 7 && $(date +%H) -lt 22 ]] && { echo "$(date +%T) 07:00 deadline, stopping the run (partial result saved)"; pkill -f "agent3.py 10"; pkill -f "llama-server.*UD-IQ4_XS"; break; }
  sleep 30
done
wait $runner 2>/dev/null; echo "$(date +%T) DONE"
