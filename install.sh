#!/usr/bin/env bash
# Puts a freshly built and tested mod into the game's own mod folder. Undo: delete that one folder.
# It refuses while the game runs, because the game may hold the file or load half of it.
set -euo pipefail
cd "$(dirname "$0")"
shopt -s nullglob
running() { local all; all="$(/mnt/c/Windows/System32/tasklist.exe /FO CSV /NH)" || { echo "cannot see which programs run, so nothing was installed" >&2; exit 1; }
  grep -qi '^"cities.exe"' <<<"$all"; }
if running; then echo "Cities: Skylines is running. Save, quit, and run this again." >&2; exit 1; fi
data=(/mnt/c/Users/*/AppData/Local/"Colossal Order"/Cities_Skylines)
[ "${#data[@]}" -eq 1 ] || { echo "expected one game data folder, found ${#data[@]}" >&2; exit 1; }
./test.sh >/dev/null || { echo "tests failed, so nothing was installed; run ./test.sh to see why" >&2; exit 1; }
if running; then echo "the game was started meanwhile, so nothing was installed" >&2; exit 1; fi
target="${data[0]}/Addons/Mods/ClaudeBridge"
mkdir -p "$target"
cp build/ClaudeBridge.dll "$target/"
cmp build/ClaudeBridge.dll "$target/ClaudeBridge.dll"
echo "tested and installed to $target"
