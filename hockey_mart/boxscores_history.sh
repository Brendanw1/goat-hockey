#!/bin/zsh
# Historical gamecenter boxscores 2024→2010 (free league API) — replaces the
# BDL box tier lost at trial cancel. Waits for the 2025-26 sweep to finish
# (one puller per API).
cd "$(dirname "$0")" || exit 1
PY="$HOME/Projects/LLM_knowledgeBase/.venv/bin/python"
LOG=boxscores_history.log

while pgrep -f "nhl_direct.py --boxscores 2025" >/dev/null 2>&1; do sleep 60; done
{
  for ss in $(seq 2024 -1 2010); do
    echo "=== boxscores season $ss $(date) ==="
    $PY nhl_direct.py --boxscores $ss || echo "FAILED boxscores $ss"
  done
  echo "=== boxscores history done $(date) ==="
} >> "$LOG" 2>&1
