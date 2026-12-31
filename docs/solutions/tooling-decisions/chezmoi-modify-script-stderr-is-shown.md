---
title: "chezmoi shows a modify_ script's stderr during apply, diff and status"
date: 2026-12-31
category: tooling-decisions
module: chezmoi
problem_type: tooling_decision
component: tooling
severity: low
applies_when:
  - "A modify_ script needs to warn the user (a value reset, a key it refuses to merge)"
  - "Deciding whether a modify_ script's warning will be seen or needs another channel"
tags: [chezmoi, modify-script, stderr, warnings]
---

# chezmoi shows a modify_ script's stderr during apply, diff and status

## Finding

chezmoi passes a `modify_` script's stderr straight through to the terminal, and the script's stdout stays the target's new contents. A warning written with `>&2` is shown on every command that runs the script. Checked with chezmoi v2.75.1:

| Command | stderr shown |
|---|---|
| `chezmoi apply` | yes |
| `chezmoi diff` | yes, above the diff |
| `chezmoi status` | yes |

The script runs on each of these, so the warning repeats on every `diff` or `status` until the change has been applied.

## Used by

`chezmoi/dot_claude/modify_settings.json` warns on stderr when it resets a pinned `enabledPlugins` value that was toggled by hand (#57).

## Re-checking on a new chezmoi version

Use a scratch source and destination, so the real home directory is left alone:

```sh
S=$(mktemp -d); mkdir -p "$S/src" "$S/dst"
printf '#!/bin/sh\necho WARN >&2\ncat; echo x\n' > "$S/src/modify_f.txt"
echo a > "$S/dst/f.txt"
for c in diff status apply; do
  echo "--$c"; chezmoi "$c" --source "$S/src" --destination "$S/dst" --persistent-state "$S/st.boltdb" --force
done
```

`WARN` should appear under every heading.
