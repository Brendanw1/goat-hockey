#!/bin/zsh
# GOAT hockey — 7-day GOAT-trial harvest chain for the NHL (owner 2026-11-15:
# the NHL trial is 7 days, all stats; supersedes the 48h/sport note for NHL).
# Capacity at the owner's 5 req/min rule: 7d x 300/h = ~50,400 requests.
# Need: spine+registry+periods ~2.0K, snapshot ~0.3K, box ~11.4K, plays ~19K,
# props-2025 ~1.3K => ~34K total => fits with ~2 days margin.
# Order puts TRIAL-GATED pulls first (period stats, lineups, opening odds,
# 2026 props) — those die when the window closes; box/plays survive it.
# Every step is receipt/cursor-deduped: re-run this script to resume.
cd "$(dirname "$0")" || exit 1
PY="$HOME/Projects/LLM_knowledgeBase/.venv/bin/python"
LOG=harvest_nhl_trial.log

# wait out any in-flight puller so two processes never share the 5/min cap
while pgrep -f "nhl_pull.py" >/dev/null 2>&1; do sleep 60; done

{
  echo "=== chain start $(date) ==="
  $PY nhl_pull.py --games-all 1988 2026   || echo "FAILED games-all $(date)"
  $PY nhl_pull.py --registry              || echo "FAILED registry $(date)"
  $PY nhl_pull.py --periods-all 2010 2026 || echo "FAILED periods-all $(date)"
  $PY nhl_pull.py --trial-snapshot        || echo "FAILED trial-snapshot $(date)"
  # GATED FIRST (owner direction 2026-11-16: pull player period stats; the
  # window closes 2026-11-22 while box/plays survive it). Newest seasons
  # first — if the window closes mid-run, we lose old seasons, not recent.
  for ss in 2026 2025 2024 2023 2022 2021 2020 2019 2018 2017 2016 2015 2014 2013 2012 2011 2010; do
    $PY nhl_pull.py --player-periods $ss  || echo "FAILED player-periods $ss $(date)"
  done
  $PY nhl_pull.py --box-all 2005 2026     || echo "FAILED box-all $(date)"
  $PY nhl_pull.py --plays-all 2010 2026   || echo "FAILED plays-all $(date)"
  $PY nhl_pull.py --props-opening 2025    || echo "FAILED props-2025 $(date)"
  $PY nhl_pull.py --convert               || echo "FAILED convert $(date)"
  echo "=== chain done $(date) ==="
} >> "$LOG" 2>&1
