#!/usr/bin/env bash
# read.sh OUT_FOLDER SAVE.crp ...   Writes what is in each save to OUT_FOLDER/NAME.json. The game need not run, and saves are only read.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
[ $# -ge 2 ] || { sed -n 2p "$0" >&2; exit 2; }
mkdir -p "$1"; out="$(cd "$1" && pwd)"; shift
managed="$("$here/../game_dir.sh")/Cities_Data/Managed"
work="$(mktemp -d "$(wslpath "$(cmd.exe /c 'echo %TEMP%' 2>/dev/null | tr -d '\r')")/city-saves.XXXXXX")"
trap 'rm -rf "$work"' EXIT
cp "$managed"/{ICities,ColossalManaged,Assembly-CSharp,Assembly-CSharp-firstpass}.dll "$here/SaveReader.cs" "$work/"
python3 "$here/quiet_engine.py" "$managed/UnityEngine.dll" "$work/UnityEngine.dll"
w="$(wslpath -w "$work")"
# The newer runtime prepares only the code that is used; the 3.5 compiler matches the game's libraries.
printf '<configuration><startup><supportedRuntime version="v4.0"/></startup></configuration>' >"$work/SaveReader.exe.config"
/mnt/c/Windows/Microsoft.NET/Framework64/v3.5/csc.exe /nologo /platform:x64 /optimize+ "/out:$w\\SaveReader.exe" "/r:$w\\ICities.dll" \
  "/r:$w\\ColossalManaged.dll" "/r:$w\\Assembly-CSharp.dll" "/r:$w\\UnityEngine.dll" "$w\\SaveReader.cs"
mkdir "$work/out"
i=0; for f in "$@"; do printf '%s\t%s\n' "$(wslpath -w "$f")" "$(basename "$f" .crp)" >>"$work/list$((i++ % 4))"; done   # four at a time
status=0; pids=()
for list in "$work"/list?; do "$work/SaveReader.exe" "$w\\out" "$w\\$(basename "$list")" >"$list.log" & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || status=1; done
tr -d '\r' < <(cat "$work"/list?.log)
find "$work/out" -name '*.json' -exec cp -t "$out" {} +
exit $status
