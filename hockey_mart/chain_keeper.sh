#!/bin/zsh
# chain_keeper.sh — restarts the BDL harvest chain if it dies before
# "chain done" appears in the log (a silent 10:44 kill was observed
# 2026-11-18). Receipt/cursor-deduped: a restart is always safe. Exits
# when the chain completes or the trial window closes (2026-11-22).
cd "$(dirname "$0")" || exit 1
LOG=harvest_nhl_trial.log

while true; do
  if [[ $(date +%Y-%m-%d) > "2026-11-22" ]]; then
    echo "keeper: trial window closed $(date)" >> "$LOG"
    exit 0
  fi
  if grep -q "chain done" "$LOG" 2>/dev/null; then
    echo "keeper: chain complete $(date)" >> "$LOG"
    exit 0
  fi
  if ! pgrep -f "nhl_pull.py" >/dev/null && ! pgrep -f "harvest_nhl_trial.sh" >/dev/null; then
    echo "keeper: chain dead — restarting $(date)" >> "$LOG"
    nohup zsh harvest_nhl_trial.sh </dev/null >/dev/null 2>&1 &
    disown
  fi
  sleep 600
done
