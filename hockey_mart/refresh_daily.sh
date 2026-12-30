#!/bin/zsh
# Nightly refresh — 06:30 launchd (com.goat-hockey.refresh). Logs to refresh.log.
#
# Pull -> build -> publish.
#
#   pull     the season in progress from the league's open API: the game list
#            with scores (one request per club), then a boxscore for each
#            finished game not yet on disk. Skipped while league_pull.sh is
#            running: one puller per API, and both write the same receipts.
#   build    rebuild every doc from what is on disk (cheap, idempotent).
#   publish  mirror the export dir to R2. The site reads R2 and revalidates
#            on its own schedule, so this is the step that updates it.
#
# Publishing is all-or-nothing: if any build step fails the mirror is skipped
# and the site keeps serving the last complete bake. From 11-18 to 11-24 two
# build steps failed on every run, nothing here noticed, and the run was
# reported as clean from the last few lines of the log. Read the FAILED lines.
#
# The last check before the gate is the data date (pipeline/docstamp.py): every
# document says which games it covers, and nothing for the season in progress is
# more than three days behind the league without a printed caveat. A standings
# table once froze for a week behind a fresh build time (dictionary hazard 20).
#
# The BDL pulls were removed on 2026-11-21 when the trial ended and the key
# lost its data tiers. What they brought is complete and frozen on disk: the
# 1988-2026 games spine, team and player period stats, odds, props, leaders,
# registry. The old step deleted the season's games receipt and file before
# re-pulling, which after the cancel meant delete-then-fail every night.
cd "$(dirname "$0")" || exit 1
PY="$HOME/Projects/LLM_knowledgeBase/.venv/bin/python"
LOG=refresh.log

# Hold the Mac awake while the refresh runs. On the charger always; on battery
# for at most twenty minutes and only above 40% charge. With the lid shut a
# sleeping Mac stirs for a few seconds every quarter hour, and on 12-27 and
# 12-29 a one-minute refresh took two hours in those slices. The long pulls
# pass no second argument and are held on the charger only. See hold_wake.sh.
./hold_wake.sh $$ 1200 >/dev/null 2>&1 &


# the season in progress is named by its start year: 2026 runs Oct 2026 - Jun 2027
SEASON=$(date +%Y)
MONTH=$(date +%m); MONTH=${MONTH#0}
[ "$MONTH" -lt 7 ] && SEASON=$((SEASON - 1))

FAILED=0
step() {  # step <label> <command...>: output to the log, one FAILED line on error
  local label=$1; shift
  "$@" >> "$LOG" 2>&1 || { echo "FAILED $label"; FAILED=1; }
}

{
  echo "=== refresh start $(date) ==="
  if pgrep -f "nhl_direct.py" >/dev/null 2>&1; then
    echo "league-API puller running — skipping the pull, rebuilding from disk"
  else
    step "season schedule" $PY nhl_direct.py --club-schedule "$SEASON"
    step "boxscores $SEASON" $PY nhl_direct.py --boxscores "$SEASON"
    step "game stats $SEASON" $PY pull_game_stats.py "$SEASON"
  fi
  step "games mart"  $PY ../pipeline/build_games_mart.py
  step "schedule"    $PY ../pipeline/build_schedule_features.py
  step "era"         $PY ../pipeline/build_era_analytics.py
  step "periods"     $PY ../pipeline/build_periods.py
  step "box mart"    $PY ../pipeline/build_box_mart.py
  step "team stats"  $PY ../pipeline/build_stats.py
  step "bake"        $PY ../pipeline/hockey_export.py
  step "xg surface"  $PY ../pipeline/build_xg_surface.py
  if [ "$FAILED" -eq 0 ]; then
    step "data date" $PY ../pipeline/docstamp.py --season "$SEASON" --quiet
  fi
  if [ "$FAILED" -eq 0 ]; then
    step "r2 sync" $PY r2_sync.py
    [ "$FAILED" -eq 0 ] && echo "published to R2"
  fi
  [ "$FAILED" -eq 0 ] || echo "NOT PUBLISHED — the site keeps the last complete bake"
  echo "=== refresh done $(date) ==="
} >> "$LOG" 2>&1
