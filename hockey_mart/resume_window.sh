#!/bin/zsh
# resume_window.sh — end of the 2026-11-20 07:00-10:00 maintenance window.
# Restores the launchd-managed pulls + nightly refresh + web server.
LOG=~/Projects/goat-hockey/hockey_mart/harvest_nhl_trial.log

launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.goat-hockey.harvest.plist 2>/dev/null
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.goat-hockey.refresh.plist 2>/dev/null
launchctl kickstart gui/$(id -u)/com.goat-hockey.harvest 2>/dev/null
(cd ~/Projects/goat-hockey/web && nohup npm start </dev/null > /tmp/goat_web.log 2>&1 &)
sleep 10
CH=$(pgrep -f "nhl_pull.py" | wc -l | tr -d ' ')
WEB=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 http://localhost:3000)
echo "=== RESUMED $(date) — pullers: $CH | web: $WEB ===" >> "$LOG"
