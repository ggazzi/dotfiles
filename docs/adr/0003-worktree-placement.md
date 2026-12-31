# Long-lived worktrees go in `<repo>_worktrees/`, short-lived ones stay in `.claude/worktrees/`

Linked worktrees are placed by how long they live:

- **Long-lived** Linked worktrees, created by hand or by Claude for an issue or PR, go in `<parent of Main checkout>/<repo>_worktrees/<slug>`. They are created with plain `git worktree add`, and work in them happens in a fresh `claude` session started there. The path is relative to the Main checkout (first entry of `git worktree list`), never to the current Linked worktree.
- **Short-lived** Linked worktrees (subagent `isolation: worktree`, workflow agents, `EnterWorktree` for throwaway work) stay in Claude Code's default `.claude/worktrees/`. They may nest under a Linked worktree; that's accepted, because Claude Code cleans them up and the global git ignore (`dot_config/git/ignore`) hides them.

Claude learns the rule from one line in the global CLAUDE.md (`dot_claude/CLAUDE.md`). No hook is added.

Before this there was no convention: Linked worktrees were scattered across sibling folders, in-repo `.claude/worktrees/` and `.worktrees/`, a `<repo>-wt/` folder, `~/.cursor/worktrees/` and a central folder. Siblings cluttered the workspace folder, in-repo ones were hidden and showed up as untracked files, and a Claude session inside a Linked worktree nested new Linked worktrees inside it (#37, #49).

## Claude Code facts this rests on

From the Claude Code docs (worktrees in common workflows, settings, hooks reference):

- The default location is `<git toplevel>/.claude/worktrees/<name>/`, and no setting changes it. The `worktree.*` settings cover only the base branch and background isolation.
- A `WorktreeCreate` hook replaces the git logic entirely. After that, subagent worktrees are no longer cleaned up automatically, and branch deletion is ours.
- `EnterWorktree` into a path outside `.claude/worktrees/` always asks for approval.
- A `git worktree add` run through Bash doesn't trigger `WorktreeCreate`.

So Claude's tools can't be pointed at `<repo>_worktrees/` cheaply, but plain `git worktree add` can put a long-lived Linked worktree there without touching them.

## Consequences

- `<repo>_worktrees/` sorts right next to `<repo>`, is visible in `ls` and editor folder pickers, and adds at most one entry per repo to the workspace folder.
- Long-lived Linked worktrees go against Claude Code's default location on purpose. Don't "fix" them back into `.claude/worktrees/`.
- Moving a Linked worktree breaks `claude --resume` for sessions recorded under its old path.

## Considered Options

- **In-repo `.claude/worktrees/` for everything**: rejected; hidden, and nests under Linked worktrees.
- **Plain siblings (`<repo>-<x>`)**: rejected; clutters the parent folder.
- **Hidden `<parent>/.worktrees/<repo>/`**: rejected; invisible in `ls` and editor folder pickers.
- **A `WorktreeCreate` hook to redirect**: rejected; takes over all of Claude's worktree creation, and then removal, branch deletion and subagent cleanup are ours to handle.
- **A blocking `PreToolUse` hook (#37)**: rejected; overhead on every call, and it treats the symptom.
