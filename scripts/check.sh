#!/usr/bin/env bash
# Everything that can be checked without the game. CI runs exactly this.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0
bad() { printf 'FAIL: %s\n' "$1"; [ -z "${2:-}" ] || printf '%s\n' "$2"; fail=1; }

# In CI a missing validator is a failure: a check that did not run must not look like one that passed.
missing() { if [ -n "${CI:-}" ]; then bad "$1 was not checked ($2)"; else echo "skipped $1 ($2)"; fi; }

echo "== tests"
for t in tests/test_*.py; do python3 "$t" >/tmp/check.$$ 2>&1 || bad "$t" "$(cat /tmp/check.$$)"; done
rm -f /tmp/check.$$

echo "== scripts and data can be read"
for f in *.sh scripts/*.sh skills/*/scripts/*.sh; do bash -n "$f" || bad "$f"; done
python3 - <<'PY' || bad "data files"
import json, pathlib
for f in [pathlib.Path("package.json"), *pathlib.Path("skills").rglob("*.json")]:
    json.loads(f.read_text(encoding="utf-8"))
PY

echo "== links and skill"
for l in CLAUDE.md .claude/skills/* .agents/skills/*; do { [ -L "$l" ] && [ -e "$l" ]; } || bad "$l is not a working link"; done
for d in skills/*/; do
  name="$(basename "$d")"
  grep -qx "name: $name" "$d/SKILL.md" || bad "the name in $d/SKILL.md differs from its folder"
  if command -v agentskills >/dev/null; then agentskills validate "$d" || bad "skill $d"; else missing "the skill format" "pip install skills-ref"; fi
done

echo "== recipe format"
if command -v introspection >/dev/null; then
  # The checker wants a deployment manifest. This recipe is not deployed, so it gets a temporary one.
  manifest="$(mktemp -d)"
  mkdir "$manifest/.introspection"
  printf 'name: cities-skylines\npath: recipe\ndescription: Check only\n' >"$manifest/.introspection/check.yaml"
  git ls-files -z --cached --others --exclude-standard | tar --null -T - -cf - | { mkdir "$manifest/recipe" && tar -C "$manifest/recipe" -xf -; }
  report="$(introspection check --non-interactive --work-dir "$manifest" 2>&1)" || bad "recipe format" "$report"
  tail -1 <<<"$report"
  rm -rf "$manifest"
else missing "the recipe format" "npm install -g @introspection-ai/cli"; fi

echo "== nothing private and nothing of the game's"
tracked="$(git ls-files)"
found="$(grep -iE '\.(dll|crp|locale|exe|png|jpe?g)$|^cities/' <<<"$tracked" | grep -vE '^docs/images/[a-z-]+\.jpg$' || true)"
[ -z "$found" ] || bad "files that do not belong in public:" "$found"
R='/ro''ot/'; G='generated with'' \['; C='co-author''ed-by:'   # in parts, so that this file does not match itself
found="$(git grep -nIE "(/home/[a-z][a-z0-9_-]*/|/Users/[A-Za-z][A-Za-z0-9_-]*/|$R)" || true)"
[ -z "$found" ] || bad "personal paths:" "$found"
found="$(git grep -nIiE "($G|$C)" || true; git log --format='%h %B' 2>/dev/null | grep -iE "($G|$C)" || true)"
[ -z "$found" ] || bad "agent attribution:" "$found"

# Nobody should have to take the game apart to use this. The names are written in two parts, so that this line does not find itself.
found="$(git grep -nIiE "(il""spy|dn""spy|il""dasm|mono""dis|dot""peek|de4""dot|de""compil)" || true)"
[ -z "$found" ] || bad "a step that takes the game apart:" "$found"

if ((fail)); then echo "CHECKS FAILED"; exit 1; fi
echo "ALL CHECKS PASSED"
