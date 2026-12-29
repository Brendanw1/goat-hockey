#!/bin/zsh
# hold_wake.sh <pid> [battery-seconds] — keep the Mac awake while <pid> runs.
#
# A sleeping Mac runs nothing. With the lid shut the system only stirs for a
# few seconds every quarter hour or so, so a job that takes a minute awake
# takes two hours in those fragments (2026-12-27: 06:35 to 08:39; 2026-12-29:
# 06:33 to 08:04). A sleep assertion held from the first second of such a
# wake keeps it open: on 2026-12-28, on the charger, the nightly finished in
# 86 seconds.
#
# On the charger the hold is always taken. On battery it is taken only for a
# job that asks for it with a second argument, the number of seconds it may
# be held on battery, and only while the charge is at least 40%. It is
# released under 30%. A long pull gives no second argument and is never held
# on battery: on 2026-12-25 an EDGE pull held on battery took the owner's
# MacBook to 1% and it shut down at 01:01, mid-pull. Every pull is receipted,
# so a job that waits for the charger loses nothing but time.
#
#   ./hold_wake.sh $$ >/dev/null 2>&1 &          a long pull: charger only
#   ./hold_wake.sh $$ 1200 >/dev/null 2>&1 &     a short job: up to 20 min on battery
#
# Each decision is appended to hold_wake.log beside this file. HOLD_WAKE_FORCE=
# batt, HOLD_WAKE_MIN_BATT and HOLD_WAKE_INTERVAL are for testing.
set -u
target="${1:?usage: hold_wake.sh <pid> [battery-seconds]}"
cap="${2:-0}"
holder=""
state=""
interval="${HOLD_WAKE_INTERVAL:-30}"
min_batt="${HOLD_WAKE_MIN_BATT:-40}"
since=0

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') job $target: $*" >> "${0:A:h}/hold_wake.log"; }
say() { [ "$1" = "$state" ] && return; state="$1"; log "$2"; }
on_charger() {
  [ "${HOLD_WAKE_FORCE:-}" = "batt" ] && return 1
  pmset -g batt 2>/dev/null | grep -q "AC Power"
}
charge() {
  local pct
  pct=$(pmset -g batt 2>/dev/null | sed -n 's/.*[[:space:]]\([0-9]\{1,3\}\)%;.*/\1/p' | head -1)
  [[ "$pct" =~ ^[0-9]{1,3}$ ]] && echo "$pct"
}
take() { caffeinate -ims -w "$target" >/dev/null 2>&1 & holder=$!; }
drop() { [ -z "$holder" ] || kill "$holder" 2>/dev/null; holder=""; }
held() { [ -n "$holder" ] && kill -0 "$holder" 2>/dev/null; }

while kill -0 "$target" 2>/dev/null; do
  now=$(date +%s)
  if on_charger; then
    since=0
    held || { take; say ac "hold: charger"; }
  else
    [ "$since" -eq 0 ] && since=$now
    pct=$(charge)
    if [ "$cap" -le 0 ]; then
      held && drop
      say nocap "no hold: on battery, and this job is held on the charger only"
    elif [ -z "$pct" ] || [ "$pct" -lt $((min_batt - 10)) ]; then
      held && drop
      say low "no hold: battery at ${pct:-?}% (holds from ${min_batt}%)"
    elif [ $((now - since)) -ge "$cap" ]; then
      held && drop
      say capped "no hold: ${cap}s on battery used"
    elif [ "$pct" -ge "$min_batt" ]; then
      held || { take; say held "hold: battery at ${pct}%, for at most ${cap}s"; }
    else
      held || say floor "no hold: battery at ${pct}% (holds from ${min_batt}%)"
    fi
  fi
  sleep "$interval"
done
if [ -n "$holder" ]; then kill "$holder" 2>/dev/null; fi
case "$state" in ac|held) log "release: job ended";; esac
exit 0
