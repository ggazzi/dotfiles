@RTK.md

When reporting information to me, be extremely concise and sacrifice grammar for the sake of concision.

PDFs: don't Read them whole. Run `pdftotext -layout <file> -` in a shell or ctx_execute call and print only the lines needed; Read with `pages` only when layout or images matter.

Worktrees: long-lived ones go in `<parent of Main checkout>/<repo>_worktrees/<slug>` (Main checkout = first entry of `git worktree list`), created with `git worktree add`. Claude's own worktree tools (EnterWorktree, `isolation: worktree`) are only for short-lived work.
