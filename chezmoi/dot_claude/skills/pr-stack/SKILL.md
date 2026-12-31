---
name: pr-stack
description: Stacked GitHub PRs with `gh stack`. Use when creating, updating, rebasing or merging a stack, splitting a change into stacked PRs, or working on a PR whose base is another PR's branch.
---

A **stack** is a chain of branches, each a PR based on the one below; the bottom one targets trunk. `gh stack` (the `github/gh-stack` extension) tracks it locally and mirrors it as a stack object on GitHub. Each PR's diff is only its own layer.

## Running without a terminal

Your shell has no TTY, which changes these commands:

- `submit` skips its editor: auto-generated titles, new PRs as **drafts** (add `--open` for ready). Set titles and bodies afterwards with `gh pr edit`.
- `merge` with no prompt merges the **whole stack** with the last-used method. Merge only when the user asks, and pass the PR number to stop at plus a method: `gh stack merge <pr> --yes --squash`. A bare number is tried as a **stack number** first, so a PR number that matches another stack's number merges that stack. Confirm with `gh stack view --json` that the stack and PR are the ones meant before merging.
- `sync` aborts on a local/remote divergence; report it to the user.
- `modify`, `switch`, and argument-less `checkout` are TUI-only: ask the user to run `! gh stack modify` (or the others) themselves.

## Commands

| Task | Command |
|---|---|
| Inspect the stack | `gh stack view --json` (or `--short`) |
| Start a stack on trunk | `gh stack init <branch>` (`--base <trunk>` for a non-default trunk) |
| Adopt existing branches | `gh stack init <bottom> <mid> <top>` |
| Commit, then add a layer on top | `gh stack add -Am "<msg>" <branch>` |
| Move | `gh stack up [n]`, `down [n]`, `top`, `bottom`, `trunk` |
| Fetch someone's stack | `gh stack checkout <pr-number \| pr-url \| branch>` |
| Push and create/update PRs | `gh stack submit --auto` |
| Push only | `gh stack push` |
| Cascade-rebase after changing a layer | `gh stack rebase --upstack` |
| Rebase whole stack on latest trunk | `gh stack rebase` |
| Fetch, rebase, push, refresh PR state | `gh stack sync` (`--prune` drops merged branches) |
| Link PRs made without `gh stack` | `gh stack link <pr-or-branch>...` (bottom to top) |
| Dissolve the stack | `gh stack unstack` (`--local` keeps it on GitHub) |

Every push goes through `gh stack push`/`submit`/`sync`: atomic, `--force-with-lease`, skips merged branches. Plain `git push` and `gh pr create` set wrong bases and leave the GitHub stack object stale.

## Workflows that differ from single PRs

- **Not tracked locally**: if GitHub says a PR "is part of a stack" but `gh stack view` says the branch isn't, run `gh stack checkout <pr-number | pr-url>` first. Every other command works on the local stack only. Plain `gh pr edit --base` and `gh pr merge` are refused for stacked PRs.
- **Linked worktrees**: git refuses to rebase a branch that is checked out in another worktree, so `rebase`, `sync` and `checkout` fail when layers live in separate worktrees. Keep the whole stack in **one** Linked worktree and move between layers with `up`/`down`. If layers were built in their own worktrees (for example by parallel subagents), remove those worktrees, or `git switch --detach` in them, before running any `gh stack` command that rewrites branches.
- **Splitting a change**: one layer per reviewable step, each building and passing tests on its own. Commit the first layer on `gh stack init <branch>`, each next with `gh stack add -Am ... <branch>`, then `gh stack submit --auto`, then `gh pr edit <n> --title ... --body ...` per PR. Each body describes only that layer's diff and names its place in the stack.
- **Changing a lower layer** (review feedback, a fix): check out that layer's branch, commit there, then `gh stack rebase --upstack` and `gh stack push`. Fix at the layer that introduced the code, never by a patch in a higher layer.
- **Rebase conflicts**: resolve, `git add`, then `gh stack rebase --continue` (never `git rebase --continue`); `gh stack rebase --abort` restores every branch.
- **Trunk moved**: `gh stack sync`. If it reports a conflict it has already restored the branches; run `gh stack rebase` to resolve.
- **Merging**: bottom-up only, through `gh stack merge`, which merges the chosen PR and everything below it atomically. Afterwards `gh stack sync --prune` retargets the rest onto trunk.
- **Restructuring** (reorder, fold, drop, rename, insert a layer): `gh stack modify`, which the user runs; then `gh stack submit` to update PRs.
- **CI or review status**: check each PR (`gh pr checks <n>`); a failure low in the stack usually explains failures above it, so fix from the bottom.
