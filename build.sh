#!/usr/bin/env bash
# Compiles the mod against the installed game. Does not install it: see install.sh.
set -euo pipefail
cd "$(dirname "$0")"
GAME="$(skills/play-cities-skylines/scripts/game_dir.sh)"
M="$(wslpath -w "$GAME/Cities_Data/Managed")"
# The game runs Mono with the .NET 2.0 runtime, so it needs the 3.5 compiler and the game's own mscorlib.
CSC=/mnt/c/Windows/Microsoft.NET/Framework64/v3.5/csc.exe
mkdir -p build
"$CSC" /nologo /noconfig /nostdlib /warnaserror+ /optimize+ /target:library "/out:$(wslpath -w build)\\ClaudeBridge.dll" \
  "/r:$M\\mscorlib.dll" "/r:$M\\System.dll" "/r:$M\\System.Core.dll" "/r:$M\\ICities.dll" "/r:$M\\UnityEngine.dll" \
  "/r:$M\\ColossalManaged.dll" "/r:$M\\Assembly-CSharp.dll" "$(wslpath -w mod)\\*.cs"
echo "built build/ClaudeBridge.dll"
