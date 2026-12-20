#!/bin/zsh
# Run the MaFaulDa test for Q2, then Q4, then score. Start by hand once CRITERIA-mafaulda.md is approved. Gates on free memory; never runs both models at once.
cd "$(dirname "$0")" || exit 1
free=$(memory_pressure | awk '/free percentage/ {gsub("%","",$5); print $5}')
[[ ${free:-0} -ge 40 ]] || { echo "ABORT: free memory ${free}%"; exit 2; }
for q in q2 q4 muse; do
  echo "$(date +%T) $q start"; .venv/bin/python mafaulda_qwen.py $q prove || { echo "ABORT: $q failed"; exit 4; }
done
.venv/bin/python score_mafaulda.py q2 q4 muse; echo "$(date +%T) DONE"
