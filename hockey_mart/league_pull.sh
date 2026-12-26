#!/bin/zsh
# league_pull.sh — the long-running league-API pulls, one puller at a time.
# Run under launchd (com.goat-hockey.league-pull, KeepAlive). A plain
# background copy of this sweep stopped without an error nine minutes into
# the 2018 season on 2026-11-22 and nothing restarted it.
#
#   1. the season in progress: game list with scores, then a boxscore for
#      every finished game not yet on disk
#   2. boxscore history 2018 -> 2010
#
# Pull only, no builds: the nightly refresh (refresh_daily.sh) rebuilds the
# docs and publishes them, and skips its own pull while this is running —
# two pullers would double the request rate and write the same receipts
# database. Every game is receipted, so a restart pulls only what is missing.
#
# Exits non-zero when a season failed, which is what makes launchd run it
# again; it then waits ten minutes first so a dead API cannot spin it.
cd "$(dirname "$0")" || exit 1
PY="$HOME/Projects/LLM_knowledgeBase/.venv/bin/python"
LOG=league_pull.log

# Hold the Mac awake while the pull runs, on charger power only, and let go the
# moment the charger is off. A sleeping Mac runs nothing, and an awake one on
# battery ran the owner's battery to 1% on 2026-12-25. See hold_wake.sh.
./hold_wake.sh $$ >/dev/null 2>&1 &


# the season in progress is named by its start year: 2026 runs Oct 2026 - Jun 2027
SEASON=$(date +%Y)
MONTH=$(date +%m); MONTH=${MONTH#0}
[ "$MONTH" -lt 7 ] && SEASON=$((SEASON - 1))
STATUS=0

{
  echo "=== league pull start $(date) (season $SEASON) ==="
  $PY nhl_direct.py --club-schedule "$SEASON" || { echo "FAILED club schedule $SEASON"; STATUS=1; }
  $PY nhl_direct.py --boxscores "$SEASON" || { echo "FAILED boxscores $SEASON"; STATUS=1; }
  for ss in $(seq 2018 -1 2010); do
    echo "=== boxscores season $ss $(date) ==="
    $PY nhl_direct.py --boxscores "$ss" || { echo "FAILED boxscores $ss"; STATUS=1; }
  done
  echo "=== league pull done $(date) (status $STATUS) ==="
} >> "$LOG" 2>&1

[ "$STATUS" -eq 0 ] || sleep 600
exit "$STATUS"
