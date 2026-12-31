---
title: "Measure Claude Code's Fixed overhead and trim it with settings"
date: 2026-12-31
category: tooling-decisions
module: claude-code
problem_type: tooling_decision
component: tooling
severity: medium
applies_when:
  - "Claude Code was upgraded, or plugins, MCP servers or connectors were added, and you want to know what each session now costs before any work"
  - "You are deciding whether to remove a tool, skill or feature from Claude Code's system prompt, and want its measured cost first"
tags: [claude-code, fixed-overhead, system-prompt, proxy, settings, skills, permissions]
---

# Measure Claude Code's Fixed overhead and trim it with settings

## Context

Every Claude Code session starts with a large first request: system prompt, tool definitions, skill listing, MCP and connector instructions, memory and hook text. That's the **Fixed overhead** (see GLOSSARY.md). It isn't visible in the UI, so you can't tell which parts are worth removing or whether a change helped. issue:trim-system-prompt-bloat#39 measured it, then cut it in four **Change sets** through the chezmoi-managed `~/.claude/settings.json` (`chezmoi/dot_claude/modify_settings.json`).

Result on Claude Code 2.1.352, `claude-opus-5-5`, 2026-12-31:

| | Baseline | After CS1 | After CS2 | After CS3 | After CS4 | Total |
|---|--:|--:|--:|--:|--:|--:|
| dotfiles | 46,031 | 44,948 | 35,394 | 31,112 | 30,510 | −15,521 (−34%) |
| Vault | 44,091 | 42,700 | 33,090 | 27,949 | 26,808 | −17,283 (−39%) |

Per-step numbers, byte tables and `/context` breakdowns are in the comments on issue:trim-system-prompt-bloat#39.

## Guidance

### Measure

The harness for all of this is committed in `tools/claude-overhead/` (runner, `expect` driver, one analyzer, see its README). Use it rather than writing a new one.

1. **Proxy.** Use Matt Pocock's single-file logging proxy ([gist](https://gist.github.com/mattpocock/5b3d76ea21f5f698aefded47a9cea3b1), linked from [this article](https://www.aihero.dev/how-to-kill-the-bloat-in-claude-codes-system-prompt)). Read it in full before running it: it sees your credentials and prompts. Patch its `listen(PORT, …)` to `listen(PORT, "127.0.0.1", …)`, because upstream it listens on all interfaces. Run it from the session scratchpad, never from a repo: its `logs/` hold full prompts, including any email or calendar text from Vault sessions. `PORT=<n>` lets two measurements run at once.
2. **Interactive session, never `claude -p`.** Print mode loads no claude.ai connectors, no artifacts MCP and no server instructions, so it reads ~14k tokens low (32,368 vs 46,031 at baseline). Drive the interactive TUI with `expect`:

   ```tcl
   # expect session.exp <dir> <logfile> [claude args...]
   set dir [lindex $argv 0]; set out [lindex $argv 1]
   cd $dir
   set env(ANTHROPIC_BASE_URL) http://localhost:8787
   set stty_init "rows 200 cols 160"
   log_file -noappend $out
   spawn claude {*}[lrange $argv 2 end]
   expect -timeout 25 eof            ;# let MCP servers and connectors connect
   send "hi"; expect -timeout 1 eof; send "\r"
   expect -timeout 30 eof
   send "/context"; expect -timeout 2 eof; send "\r"
   expect -timeout 15 eof
   send "\x03"; expect -timeout 1 eof; send "\x03"; expect -timeout 3 eof
   close
   ```

   Use `expect -timeout N eof` as the wait, not `sleep`, or `log_file` captures nothing. Export `LOG_WORK_AUTO=1` so the log-work SessionEnd hook stays quiet.
3. **Read the right request.** Each startup also sends a ~349 B Haiku request with no tools: ignore it. Fixed overhead is the first Opus request's real input tokens, from the response usage the proxy logs. Also record the tool count, bytes per tool, the deferred-tool names and the skills listing, plus `/context` (strip ANSI from the tty log). `/context` agreed with the proxy within 0.1k.
4. **Measure both places.** Run in this repo and in the Vault: project config and memory differ, so the numbers differ.
5. **Before and after, back to back.** Runs drift 100–400 tokens between sessions (reminders, git status, the worktree path, a random SessionStart banner). Compare against a "before" taken in the same sitting, not against an older number.
6. **Re-run incomplete sessions.** A plugin MCP server sometimes connects too late for the first request (`mcp__easel__chart` went missing once). If any tool you didn't target is missing, re-run.

### Trial a change without applying it

Don't run `chezmoi apply` to test. Put only the keys under test in a throwaway JSON file and pass `claude --settings <absolute path>`. A relative path silently failed once. It layers over live settings the way the committed merge will. Run the trial in a trusted directory (this repo or a Linked worktree), or the workspace trust dialog swallows the prompt. Commit only what the trial confirms, then check `chezmoi diff --source .` keeps `enabledPlugins`, `extraKnownMarketplaces` and `autoMode`.

### What removes what

| Mechanism | Effect on the payload | Used for |
|---|---|---|
| Bare-name `permissions.deny` (`"AskUserQuestion"`) | Drops the tool definition, or its deferred name | CS1, CS2 |
| Scoped rule (`"Tool(pattern)"`) | Keeps the definition | don't use this to trim |
| `enableArtifact: false` (not the deprecated `disableArtifact`) | Drops the artifacts MCP: 7 full tools, 35 deferred, server instructions | CS2 |
| `skillOverrides: {name: "user-invocable-only"}` | Drops the listing entry; `/name` still works | CS3 |
| `skillOverrides: {name: "off"}` | Drops the entry; `/name` reports it's disabled | CS3 |
| `autoMemoryEnabled: false` | Drops the `# Memory` section and the MEMORY.md reminder | CS4 |
| `ENABLE_CLAUDEAI_MCP_SERVERS=false` (env, undocumented) | Drops every claude.ai connector, −3.8k tokens; not committed, by choice | trial only |
| `disableRemoteControl: true` | No change; appears to be managed-policy only | trial only |

`skillOverrides` also accepts `name-only` (listed without its description). It applies to bundled skills and to plugin skills under their full namespaced name (`anthropic-skills:pdf`). `ship` and `ship-local` both match the `ship-local (ship)` entry.

### Where the tokens were

- **Full definitions cost; deferred tools barely do.** A deferred tool sends only its name (~15–40 B). Denying one saves almost nothing, so look for full definitions first. The big ones were the artifacts MCP (~23 KB with instructions), Workflow, Agent, ScheduleWakeup and AskUserQuestion.
- **The skills listing is the biggest text block,** ~31 KB at baseline. Plugin skill sets (`anthropic-skills:*`, ~7 KB) cost as much as all the unused bundled skills together.
- **Bytes over 4 is an underestimate.** Measured savings beat the byte estimate by 30–40% in every Change set. Use the proxy's token count, not bytes over 4.
- **Kept on purpose:** ReportFindings (`/code-review` output), Monitor and the multi-agent tools (still being evaluated), and the claude.ai connectors (owner's choice: ~3.8k tokens, wanted everywhere).

## Why This Matters

Without a number per change you either trim blind or not at all. With one, each removal has a measured price: CS2 (artifacts and ScheduleWakeup) alone was 9.5k tokens, while denying the deferred plan-mode tools was close to zero. Re-run the measurement after a Claude Code upgrade. New bundled skills, renamed settings and tools that become deferred or full can all move the Fixed overhead without any config change here.

## When to Apply

- After a Claude Code upgrade, or after adding plugins, MCP servers or connectors.
- Before removing anything: measure its cost first, then trial it with `--settings`.
- Not for working cost (tokens spent while working): that's **Recurring overhead**, a separate evaluation (`docs/plugin-evaluation.md`; same harness).

## Related

- issue:trim-system-prompt-bloat#39: spec and all measurements
- issue:measure-baseline#41: proxy review and baseline
- Change sets: issue:remove-plan-mode#42, issue:remove-scheduling-artifacts#43, issue:hide-unused-skills#44, issue:turn-off-auto-memory#46
- issue:measure-connectors-remote-control#47: connectors and Remote Control
- `chezmoi/dot_claude/modify_settings.json`
- `tools/claude-overhead/`: the harness
- `docs/plugin-evaluation.md`: Recurring overhead of caveman, ponytail, context-mode and RTK
- GLOSSARY.md: Fixed overhead, Change set, Recurring overhead
