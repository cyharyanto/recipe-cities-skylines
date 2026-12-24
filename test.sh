#!/usr/bin/env bash
# Client tests and mod tests side by side. Neither starts the game or touches its folders.
set -uo pipefail
cd "$(dirname "$0")"
./build.sh || exit 1
GAME="$(skills/play-cities-skylines/scripts/game_dir.sh)" || exit 1
{ python3 tests/test_client.py && python3 tests/test_health.py && python3 tests/test_town.py && python3 tests/test_atlas.py && python3 tests/test_checkup.py && python3 tests/test_style.py && python3 tests/test_quarters.py && python3 tests/test_record.py && python3 tests/test_notes.py && python3 tests/test_ear.py && python3 tests/test_agents.py; } & client=$!
(
  set -e
  T="$(mktemp -d "$(wslpath "$(cmd.exe /c 'echo %TEMP%' 2>/dev/null | tr -d '\r')")/claudebridge-test.XXXXXX")"
  trap 'rm -rf "$T"' EXIT
  cp build/ClaudeBridge.dll "$GAME"/Cities_Data/Managed/{ICities,UnityEngine,ColossalManaged,Assembly-CSharp,Assembly-CSharp-firstpass}.dll "$T/"
  W="$(wslpath -w "$T")"
  /mnt/c/Windows/Microsoft.NET/Framework64/v3.5/csc.exe /nologo /platform:x64 "/out:$W\\ModTest.exe" "/r:$W\\ClaudeBridge.dll" \
    "/r:$W\\Assembly-CSharp.dll" "/r:$W\\UnityEngine.dll" "/r:$W\\ICities.dll" "$(wslpath -w tests/ModTest.cs)"
  "$T/ModTest.exe" | tr -d '\r'
) & mod=$!
wait $client; c=$?
wait $mod; m=$?
exit $((c | m))
