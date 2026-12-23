#!/usr/bin/env bash
# One line per event worth waking for: player messages, trouble in the city, bridge state changes, and each new mod
# error once.
# Run it under the Monitor tool. The game log is polled, not tailed: tail re-reads the whole file on a Windows drive.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"   # -P, because the skill is usually reached through a link
root="$(cd "$here/../../.." && pwd)"
log="$("$root/tools/game_dir.sh")/Cities_Data/output_log.txt"
bridge="${CITY_BRIDGE:-$(echo /mnt/c/Users/*/AppData/Local/"Colossal Order"/Cities_Skylines)/ClaudeBridge}"
trap 'kill $(jobs -p) 2>/dev/null' EXIT
( last=""
  while true; do
    now=$(grep -m1 '^state=' "$bridge/state" 2>/dev/null | tr -d '\r')
    if [ -n "$now" ] && [ "$now" != "$last" ]; then echo "[bridge] $(tr -d '\r' <"$bridge/state" | tr '\n' ' ')"; last=$now; fi
    sleep 1
  done ) &
# Bash remembers what was seen, because awk may hold its input back for minutes.
( declare -A seen
  while true; do
    while IFS= read -r line; do
      [ -n "$line" ] && [ -z "${seen[$line]}" ] && [ "${#seen[@]}" -lt 40 ] && { seen[$line]=1; echo "[game error] $line"; }
    done < <(grep -a -B6 -E '^ *(at )?ClaudeBridge\.[A-Za-z]+|^\[ClaudeBridge\]' "$log" 2>/dev/null | tr -d '\r' |
      grep -a -E 'Exception|ClaudeBridge\.[A-Za-z]+[.:/]|^\[ClaudeBridge\]' | grep -v '\.dll')
    sleep 5
  done ) &
python3 -u "$here/health.py" 2>&1 &
python3 -u "$root/client/city.py" listen 2>&1
echo "[listener stopped] exit $?"
