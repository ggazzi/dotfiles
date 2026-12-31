# Dotfiles

Personal shell, editor and tool configuration, applied by chezmoi to the machines and containers I work in.

## Language

**Profile**:
The kind of environment the dotfiles are being applied to; decides which files and install steps apply. Either Workstation or Devcontainer.
_Avoid_: mode, flavor, target

**Workstation**:
A machine I own and use day to day (macOS, Linux, or Windows + WSL), where the dotfiles manage both configuration and the toolchain. On Windows + WSL, most configuration applies to the WSL side, but configuration for Windows-native tools (e.g. VS Code) applies to the Windows profile.
_Avoid_: host (ambiguous with Devcontainer Host), desktop

**Devcontainer**:
A development container started from a project's `devcontainer.json`, whose base image and toolchain belong to the project, not to the dotfiles.
_Avoid_: container (too broad), codespace (one Devcontainer Host's name for it)

**Devcontainer Host**:
The editor or service that creates a Devcontainer and runs the dotfiles bootstrap inside it: VS Code, the devcontainer CLI, Codespaces, or Zed.
_Avoid_: host (alone)

**Vault**:
My Obsidian vault of professional notes, the repo `ggazzi/dev-notes`. Its local path on each Workstation is chezmoi's `obsidianVault` data value (`chezmoi data`). Its scripts and skills rely on tools the dotfiles install.
_Avoid_: notes repo, Obsidian (alone)

**Daily note**:
The Obsidian note for one day (`Daily/YYYY-MM-DD.md` in the vault), where I capture what happened that day.
_Avoid_: journal, daily page

**Work log entry**:
One line, written by Claude, recording what was done in a Claude Code session and when. Work log entries go in the Claude log section at the bottom of the Daily note. They are one of three independent time sources, alongside manual time tracking and git history, which are cross-referenced during reviews.
Format: `- <active windows> · [[effort]] · <repository> · <sentence> · <session id, 8 chars>`. Claude writes every field but the effort link, which the vault's daily review inserts later. The repository is `owner/name` from the `origin` remote, else the directory path (`~` for home). Each entry covers only what happened since the session's previous entry, which is found by its session id; entries are kept sorted by first window start. Entries from before this format (span plus pauses, no session id) are left as written.
_Avoid_: activity (the vault's name for a reusable workflow step), session log, log line

**Active window**:
A stretch of a session with no gap over 15 minutes between messages, written `HH:MM–HH:MM`. A window crossing midnight is split (`23:40–24:00`, `00:00–00:20`), and the entry goes in the Daily note of its last message.
_Avoid_: span, pause (the old format's terms)

## Claude Code

**Fixed overhead**:
The input tokens of the first request of a fresh interactive Claude Code session sent a trivial prompt, before any work: system prompt, tool definitions, skill listing, MCP and connector server instructions, memory files and hook-injected text. Measured separately in this repo and in the Vault, since each loads different project config. Not measured with `claude -p`, which skips the connectors and reads low.
_Avoid_: context usage (also covers tokens spent while working), bloat

**Change set**:
One coherent batch of Claude Code configuration changes aimed at Fixed overhead, measured before and after as a unit. Change set #0 is the baseline: a measurement with no changes.
_Avoid_: tweak, change (alone)

**Recurring overhead**:
Text a plugin or hook adds to a session after its first request, each time a prompt is sent or a tool is called (for example a reminder re-injected on every prompt, or a tip attached to every tool result). Counted separately from the tokens the work itself consumes.
_Avoid_: working cost (also covers the work's own tokens), per-turn cost

**Readable handle**:
A `kind:slug` reference to a thing that a reader must recognize from the reference alone, typically a lasting one such as an issue, PR, ADR, plan or skill (`adr:worktree-placement`). The slug is a 2–4 word kebab of the title, or the filename stem without its numeric prefix. Issues and PRs keep their number: `issue:worktree-placement#37`. Things the reader sees with their context (commits, CI runs) keep their native ID.
_Avoid_: handle (alone), ref (git ref), tag (git tag), ID

**List label**:
An all-caps prefix of up to three letters plus a number, naming an item of a list that lives only within one conversation (`Q3` for question 3, `OPT2` for option 2). Each label is unique within the conversation. Possible answers to a question get a letter (`Q3a`); a revised item gets a version (`Q3v2`).
_Avoid_: ID, number

## Git

**Main checkout**:
The original clone of a repository; the first entry in `git worktree list`.
_Avoid_: main worktree, main repo (ambiguous with the `main` branch)

**Linked worktree**:
Any other checkout of the same repository, sharing the Main checkout's history and remotes. Placement: adr:worktree-placement.
_Avoid_: worktree (alone; git counts the Main checkout as a worktree too)
