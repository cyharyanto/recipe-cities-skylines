#!/usr/bin/env bash
# svg_to_png.sh IN.svg OUT.png   Renders a drawing with the Edge browser that Windows already has, so Claude can look at it.
set -euo pipefail
edge="/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
[ -x "$edge" ] || { echo "Edge was not found; open the SVG in any browser instead" >&2; exit 1; }
read -r w h < <(grep -oE 'viewBox="0 0 [0-9]+ [0-9]+' "$1" | head -1 | awk '{print $3, $4}')
work="$(mktemp -d "$(wslpath "$(cmd.exe /c 'echo %TEMP%' 2>/dev/null | tr -d '\r')")/city-map.XXXXXX")"
trap 'rm -rf "$work"' EXIT
{ echo '<!doctype html><meta charset="utf-8"><style>body{margin:0}svg{display:block}</style>'; cat "$1"; } > "$work/in.html"
"$edge" --headless=new --disable-gpu --user-data-dir="$(wslpath -w "$work")\\profile" --window-size="$w,$h" --hide-scrollbars \
  --screenshot="$(wslpath -w "$work")\\out.png" "file:///$(wslpath -m "$work/in.html")" >/dev/null 2>&1 || true
[ -s "$work/out.png" ] || { echo "Edge made no picture" >&2; exit 1; }
cp "$work/out.png" "$2"
