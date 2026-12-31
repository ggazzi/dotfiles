## Agent skills

### Issue tracker

Issues live as GitHub issues on `ggazzi/dotfiles`, via the `gh` CLI. Read one with `gh issue view <n> --json title,body,labels,comments`: plain `view` comes back empty under RTK. External PRs are not a triage surface. Other `gh` conventions: `docs/agents/issue-tracker.md`.

### Triage labels

Default label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) — no repo-specific overrides. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at repo root. See `docs/agents/domain.md`.

### Documented solutions

`docs/solutions/` — documented solutions to past problems (bugs, best practices, workflow patterns), organized by category with YAML frontmatter (`module`, `tags`, `problem_type`). Relevant when implementing or debugging in documented areas.

### Verifying chezmoi changes

`chezmoi diff --source .` previews what `chezmoi apply` would change. `--source` must be the repo root (it holds `.chezmoiroot`), not `chezmoi/`.
