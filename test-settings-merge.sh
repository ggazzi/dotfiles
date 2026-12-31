#!/usr/bin/env bash
# Runnable check for modify_settings.json's enabledPlugins pins.
set -euo pipefail
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
script="$(cd "$(dirname "$0")" && pwd)/chezmoi/dot_claude/modify_settings.json"

input='{"enabledPlugins":{"a@m":false,"b@m":true},"autoMode":{"x":1}}'

# Shipped pin list is empty: enabledPlugins passes through untouched, no warning.
out=$(echo "$input" | sh "$script" 2>"$tmp/err")
[ "$(echo "$out" | jq -c .enabledPlugins)" = '{"a@m":false,"b@m":true}' ] || { echo "FAIL: empty pins changed enabledPlugins: $out"; exit 1; }
[ ! -s "$tmp/err" ] || { echo "FAIL: empty pins warned: $(cat "$tmp/err")"; exit 1; }

# Temporary pin: hand-flipped a@m is reset with a warning; b@m and other keys untouched.
grep -q "^pins='{}'$" "$script" || { echo "FAIL: pin list line not found"; exit 1; }
sed "s/^pins='{}'$/pins='{\"a@m\":true,\"c@m\":false}'/" "$script" >"$tmp/pinned"
out=$(echo "$input" | sh "$tmp/pinned" 2>"$tmp/err")
[ "$(echo "$out" | jq -c .enabledPlugins)" = '{"a@m":true,"b@m":true,"c@m":false}' ] || { echo "FAIL: pins not applied: $out"; exit 1; }
[ "$(echo "$out" | jq -c .autoMode)" = '{"x":1}' ] || { echo "FAIL: autoMode changed: $out"; exit 1; }
grep -q 'a@m.*false.*true' "$tmp/err" || { echo "FAIL: no reset warning for a@m: $(cat "$tmp/err")"; exit 1; }
[ "$(wc -l <"$tmp/err")" -eq 1 ] || { echo "FAIL: expected one warning (unset c@m is not a reset): $(cat "$tmp/err")"; exit 1; }
echo ok
