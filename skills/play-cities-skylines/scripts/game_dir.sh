#!/usr/bin/env bash
# Prints the folder where Cities: Skylines is installed. CITIES_DIR wins; otherwise the usual Steam folders on every drive.
set -euo pipefail
shopt -s nullglob
if [ -n "${CITIES_DIR:-}" ]; then echo "$CITIES_DIR"; exit 0; fi
for d in /mnt/?/SteamLibrary /mnt/?/Steam /mnt/?/Games/Steam /mnt/?/Games/SteamLibrary "/mnt/c/Program Files (x86)/Steam" "/mnt/c/Program Files/Steam"; do
  game="$d/steamapps/common/Cities_Skylines"
  if [ -f "$game/Cities_Data/Managed/ICities.dll" ]; then echo "$game"; exit 0; fi
done
echo "Cities: Skylines was not found; set CITIES_DIR to its folder (the one that holds Cities.exe)" >&2
exit 1
