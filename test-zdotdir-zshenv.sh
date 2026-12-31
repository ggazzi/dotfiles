#!/usr/bin/env bash
# Runnable check for $ZDOTDIR/.zshenv: nomatch is off only in Claude Code shells.
set -euo pipefail
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cp "$(cd "$(dirname "$0")" && pwd)/chezmoi/dot_config/zsh/dot_zshenv" "$tmp/.zshenv"
cd "$tmp"

out=$(ZDOTDIR="$tmp" CLAUDECODE=1 zsh -c 'echo nonexistent*')
[ "$out" = 'nonexistent*' ] || { echo "FAIL: CLAUDECODE shell got: $out"; exit 1; }

err=$(ZDOTDIR="$tmp" env -u CLAUDECODE zsh -c 'echo nonexistent*' 2>&1 >/dev/null || true)
[[ $err == *'no matches found'* ]] || { echo "FAIL: non-Claude shell kept nomatch off: $err"; exit 1; }
echo ok
