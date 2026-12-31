#!/usr/bin/env bash
# Installs the gh-stack extension (github/gh-stack), used by the pr-stack
# skill. run_after_ (every apply) rather than run_once_: `gh extension install`
# needs `gh auth login`, so a skipped install retries on the next apply.
set -euo pipefail

if gh extension list 2>/dev/null | grep -q 'github/gh-stack'; then
    exit 0
fi

if ! gh auth status &>/dev/null; then
    echo "gh-stack: gh not authenticated, skipping (run gh auth login, then chezmoi apply)" >&2
    exit 0
fi

echo "==> dotfiles: installing gh-stack"
gh extension install github/gh-stack
