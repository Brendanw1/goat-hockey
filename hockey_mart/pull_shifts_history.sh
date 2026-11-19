#!/bin/zsh
# Historical shiftcharts backfill 2024→2010 (the RAPM unlock, free league API).
# Waits for the current nhl_direct pull to finish first (one puller per API).
cd "$(dirname "$0")" || exit 1
PY="$HOME/Projects/LLM_knowledgeBase/.venv/bin/python"
LOG=nhl_direct.log

while pgrep -f "nhl_direct.py" >/dev/null 2>&1; do sleep 60; done
{
  for ss in $(seq 2024 -1 2010); do
    echo "=== shifts season $ss $(date) ==="
    $PY nhl_direct.py --schedule $ss || echo "FAILED schedule $ss"
    $PY nhl_direct.py --shifts $ss || echo "FAILED shifts $ss"
  done
  echo "=== shifts history done $(date) ==="
} >> "$LOG" 2>&1
