#!/bin/zsh
# hold_wake.sh <pid> — keep the Mac awake while <pid> runs, on charger power.
#
# A sleeping Mac runs nothing, so a long pull holds the machine awake. An
# awake machine on battery runs the battery down: on 2026-12-25 that took the
# owner's MacBook to 1% and it shut down at 01:01, mid-pull. The first version
# of this looked for the charger once, when the job started. This one looks
# every 30 seconds: the hold is released the moment the charger is off and
# taken again when it is back. On battery the Mac may sleep and the job waits;
# every pull is receipted, so nothing is lost. With the lid shut nothing can
# hold it awake; that needs a scheduled wake (pmset repeat wakeorpoweron).
#
#   ./hold_wake.sh $$ >/dev/null 2>&1 &      from a job script, after its cd
#
# HOLD_WAKE_FORCE=batt and HOLD_WAKE_INTERVAL=seconds are for testing on a
# plugged-in Mac.
set -u
target="${1:?usage: hold_wake.sh <pid>}"
holder=""
interval="${HOLD_WAKE_INTERVAL:-30}"

on_charger() {
  [ "${HOLD_WAKE_FORCE:-}" = "batt" ] && return 1
  pmset -g batt 2>/dev/null | grep -q "AC Power"
}

while kill -0 "$target" 2>/dev/null; do
  if on_charger; then
    if [ -z "$holder" ] || ! kill -0 "$holder" 2>/dev/null; then
      caffeinate -ims -w "$target" >/dev/null 2>&1 &
      holder=$!
    fi
  elif [ -n "$holder" ]; then
    kill "$holder" 2>/dev/null
    holder=""
  fi
  sleep "$interval"
done
[ -z "$holder" ] || kill "$holder" 2>/dev/null
exit 0
