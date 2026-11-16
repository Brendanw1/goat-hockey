#!/bin/zsh
# Nightly in-season refresh — keeps the site current without ever competing
# for BDL's rate cap with the harvest chain.
#
#   - if a puller is running (harvest chain): NO API CALLS; rebuild the mart
#     + bake from whatever is on disk (cheap, idempotent)
#   - if free: force-refresh the in-progress season's games spine + standings
#     (games_2026 receipt is deleted so it re-pulls; ~3 min at 5 req/min)
#     then rebuild + bake
#
# launchd: com.goat-hockey.refresh (06:30 daily). Logs to refresh.log.
cd "$(dirname "$0")" || exit 1
PY="$HOME/Projects/LLM_knowledgeBase/.venv/bin/python"
LOG=refresh.log

{
  echo "=== refresh start $(date) ==="

  if pgrep -f "nhl_pull.py" >/dev/null 2>&1; then
    echo "puller running — local rebuild only"
  else
    echo "puller free — refreshing in-progress season"
    sqlite3 nhl_state.db "DELETE FROM receipts WHERE step='games' AND key='games_2026';" 2>/dev/null
    rm -f data/raw/games_2026.pages.jsonl data/raw/games_2026.cursor
    sqlite3 nhl_state.db "DELETE FROM receipts WHERE step='registry' AND key='standings_2026';" 2>/dev/null
    rm -f data/raw/standings_2026.pages.jsonl data/raw/standings_2026.cursor
    $PY nhl_pull.py --games 2026 >> "$LOG" 2>&1 || echo "FAILED games 2026"
    $PY nhl_pull.py --registry >> "$LOG" 2>&1 || echo "FAILED registry"
  fi

  $PY ../pipeline/build_games_mart.py || echo "FAILED games mart"
  $PY ../pipeline/build_schedule_features.py || echo "FAILED schedule"
  $PY ../pipeline/build_era_analytics.py || echo "FAILED era"
  $PY ../pipeline/build_periods.py || echo "FAILED periods"
  $PY ../pipeline/hockey_export.py || echo "FAILED bake"
  echo "=== refresh done $(date) ==="
} >> "$LOG" 2>&1
