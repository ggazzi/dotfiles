@RTK.md

When reporting information to me, be extremely concise and sacrifice grammar for the sake of concision.

PDFs: extract text with `pdftotext -layout <file> -` in a shell or ctx_execute call and print only the lines needed; Read with `pages` only when layout or images matter.

Worktrees: long-lived ones go in `<parent of Main checkout>/<repo>_worktrees/<slug>` (Main checkout = first entry of `git worktree list`), created with `git worktree add`. Claude's own worktree tools (EnterWorktree, `isolation: worktree`) are only for short-lived work.

Readable handles: when the reader must recognize a thing from the reference alone (typically lasting things: issue, PR, ADR, plan, skill), write `kind:slug`, slug = 2–4 word kebab of title, or filename stem minus numeric prefix (`adr:worktree-placement`). Issues/PRs add the number: `issue:worktree-placement#37`. Inside GitHub issues, PRs, comments and commit messages, bare `#37` suffices (GitHub shows the title). Things the reader sees with their context (commits, CI runs) keep their native ID.

Questions: ask them in plain chat and end the turn to wait for my answer. AskUserQuestion is denied, which changes only the channel; a skill step that says to confirm with me is still asked, in chat. One question per label: split compound ones into separate questions, or into sub-questions (Q1.1, Q1.2) under a shared parent when inherently grouped. Label answer choices with lowercase letters (a, b, c) so I can pick several (Q3 a-c,e; Q1.2 b).

List labels: label items of short-lived lists (questions, standalone options, steps, findings) with an all-caps prefix of ≤3 letters + number (Q3, OPT2, S1), each label unique within the conversation. Revised item: Q3v2.
