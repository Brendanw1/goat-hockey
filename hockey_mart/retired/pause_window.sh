#!/bin/zsh
# pause_window.sh — owner-directed maintenance window 2026-11-20 07:00-10:00.
# Stops ALL goat-hockey work + data pulling + web. Launched by automation.
LOG=~/Projects/goat-hockey/hockey_mart/harvest_nhl_trial.log

launchctl bootout gui/$(id -u)/com.goat-hockey.harvest 2>/dev/null
launchctl bootout gui/$(id -u)/com.goat-hockey.refresh 2>/dev/null
pkill -f "nhl_pull.py" 2>/dev/null
pkill -f "nhl_direct.py" 2>/dev/null
pkill -f "chain_keeper.sh" 2>/dev/null
pkill -f "harvest_nhl_trial.sh" 2>/dev/null
pkill -f "next-server" 2>/dev/null
pkill -f "npm start" 2>/dev/null
sleep 3
LEFT=$(ps aux | grep -E "nhl_pull|nhl_direct|harvest_nhl|chain_keeper|next-server" | grep -v grep | wc -l | tr -d ' ')
echo "=== PAUSE WINDOW ACTIVE $(date) — residual processes: $LEFT ===" >> "$LOG"
