#!/bin/zsh
# edge_pull.sh — the complete NHL EDGE pull, tier by tier, under launchd
# (com.goat-hockey.edge-pull, KeepAlive). A plain background pull of this
# length has died silently before (league_pull.sh, 2026-11-22); every request
# is receipted, so a restart pulls only what is missing.
#
#   tier 1 skater-detail, 2 goalie-detail, 3 team, 4-7 the skater detail
#   endpoints — EDGE_TIERS in nhl_direct.py. About 39,000 requests, ~13 h at
#   the 1.2 s pacing; tiers 1-3 (~3.3 h) are what the §18-§22 reads need.
#
# Between tiers: the season in progress from the gamecenter feed (game list
# with scores, then a boxscore per finished game not yet on disk). The nightly
# refresh skips its own pull while any puller runs, so this is what keeps the
# site current during the pull.
#
# Exits non-zero when a tier failed, which is what makes launchd run it
# again; it then waits ten minutes first so a dead API cannot spin it.
cd "$(dirname "$0")" || exit 1
PY="$HOME/Projects/LLM_knowledgeBase/.venv/bin/python"
LOG=edge_pull.log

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
  echo "=== edge pull start $(date) (season $SEASON) ==="
  for tier in 1 2 3 4 5 6 7; do
    echo "=== edge tier $tier $(date) ==="
    $PY nhl_direct.py --edge-tier $tier || { echo "FAILED edge tier $tier"; STATUS=1; break; }
    $PY nhl_direct.py --club-schedule "$SEASON" || echo "FAILED club schedule $SEASON"
    $PY nhl_direct.py --boxscores "$SEASON" || echo "FAILED boxscores $SEASON"
  done
  echo "=== edge pull done $(date) (status $STATUS) ==="
} >> "$LOG" 2>&1

[ "$STATUS" -eq 0 ] || sleep 600
exit "$STATUS"
