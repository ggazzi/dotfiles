# Plugin evaluation: caveman, ponytail, context-mode, RTK

Findings report for issue:evaluate-always-loaded-context#22. Status: measurement setup and frequency baseline done (#62). Per-plugin cost, benefit and verdicts are added by #58–#61.

Terms: **Fixed overhead** and **Recurring overhead** as in GLOSSARY.md.

## Method

- **Exact cost: the proxy.** The logging proxy from issue:measure-baseline#41, run from the scratchpad, never from a repo. Interactive sessions only: `claude -p` skips the connectors and reads ~14k tokens low. The harness is `tools/claude-overhead/` (see its README). `run.sh` runs one session with a `--settings` file, the plugin's on/off state set there and nothing applied. `analyze.py A B` diffs two runs and totals output tokens per run (main thread, subagents, housekeeping); `--subagent N` does the same for a subagent thread.
  - Fixed overhead delta: first main request with the plugin on, minus off, in the same sitting (runs drift 100–400 tokens between sessions).
  - Recurring overhead: the parts injected after the first request, read from the last request of an A/B run, by kind (per prompt, per tool call), with token deltas per request.
- **Frequency: the transcripts.** `count-injections.py` reads `~/.claude/projects` and counts each recurring injection per session, by session type. The counts only scale the proxy's per-injection sizes, so they are never used for sizes themselves.
- **Benefit.** `rtk gain` and `ctx stats` for savings claims. For caveman and ponytail: one A/B replay per session type, a real past prompt (below) in a throwaway Linked worktree, plugin on vs off, judged on output tokens, diff size (coding) and the owner's blind pick.
- **Privacy.** Proxy logs, transcript extracts, replay prompt texts and A/B outputs stay in the scratchpad `<Main checkout>/.scratch/plugin-eval/` (gitignored). This report names prompts by source session only.

## Base configuration

Measured 2026-12-31, after issue:trim-system-prompt-bloat#39 (Change sets #1–#4 in `chezmoi/dot_claude/modify_settings.json`, `pins` still empty).

| | |
|---|---|
| Claude Code | 2.1.352, `claude-opus-5-5` (`opus[1m]`), effort medium |
| Global `enabledPlugins` | caveman on, ponytail on, **context-mode off**, mattpocock-skills on, compound-engineering off |
| Versions | caveman `25d22f8`, ponytail 4.8.4, context-mode 1.0.169, RTK 1.4.0 |
| RTK | `RTK.md` included from the global CLAUDE.md, Bash `PreToolUse` hook `rtk hook claude` |
| Vault | its own settings turn off caveman, ponytail and context-mode (dev-notes `c5caf14`, 2026-12-23) |
| Fixed overhead, this repo | 28,092 tokens (Linked worktree, base settings); 29,169 with caveman off and context-mode on, so +1,077 for that swap |

context-mode was on for most of the transcript window (Nov 17 to Dec 31) and is off now. Its rows below cover the sessions where it was on.

## What each subject injects

From the plugins' hook configs, checked against the transcripts:

| Subject | Fixed (SessionStart) | Recurring |
|---|---|---|
| caveman | ruleset | `UserPromptSubmit` reminder on every prompt (165 B, proxy) |
| ponytail | ruleset; again on resume, `/clear` or compaction | `SubagentStart`: full ruleset into every subagent. `UserPromptSubmit` only on `/ponytail` mode changes |
| context-mode | routing block (~4.6 KB) | `PreToolUse` tips on Read and Bash; `PreToolUse:Agent` rewrites every subagent prompt (adds routing text); rewrites its own `ctx_execute` calls |
| RTK | `RTK.md` (via CLAUDE.md) | `PreToolUse:Bash` rewrites the command to `rtk ...` (no text added; changes the output size) |

## Session types

183 interactive sessions from 2026-11-17 to 2026-12-31 that sent a prompt and called a tool. `claude -p` runs and the proxy's bare "hi" runs are excluded. `count-injections.py` classifies each session; the first rule that matches wins:

1. **coding**: `implement`, `implement-spec` or `tdd` skill, or ≥10 edits to code files
2. **domain modeling**: `grilling`, `grill-with-docs` or `domain-modeling` skill
3. **ticket/spec**: `to-spec`, `to-tickets`, `to-issues`, `to-prd` or `triage` skill, or ≥3 `gh issue create|edit`
4. **notes (Vault)**: any other session in the Vault
5. **coding**: ≥3 edits to code files
6. **ops/CI**: the rest (git and PR housekeeping, status questions, CI)

It's a keyword heuristic. `wayfinder` sessions (design exploration) fall into coding or ops/CI depending on their edits. One harness smoke session (2026-12-31) is counted under ops/CI.

| Type | Sessions | Median prompts | Bash | Read | Agent | Subagents |
|---|--:|--:|--:|--:|--:|--:|
| coding | 86 | 7.5 | 50.5 | 12 | 0 | 1 |
| ops/CI | 35 | 2 | 6 | 0 | 0 | 0 |
| notes (Vault) | 30 | 4.5 | 13 | 2 | 0 | 0 |
| ticket/spec | 7 | 4 | 16 | 2 | 0 | 0 |
| domain modeling | 25 | 6 | 15 | 2 | 0 | 0 |

## Injection frequency

Each cell is the mean number of times the injection fired per session, with fires per unit in brackets (sum over sum). Only sessions with the plugin on are counted. The mean is what scales: expected Recurring overhead per session = mean fires × size per fire (from the proxy).

| Plugin | Injection | Unit | coding | ops/CI | notes (Vault) | ticket/spec | domain modeling |
|---|---|---|--:|--:|--:|--:|--:|
| caveman | per-prompt reminder | prompt | 10.1 (1.09) | 2.6 (0.95) | 9.4 (1.12) | 5.3 (1.00) | 7.1 (1.02) |
| caveman | SessionStart again | prompt | 0.1 (0.01) | 0 | 0 | 0 | 0 |
| ponytail | SubagentStart ruleset | subagent | 1.4 (0.99) | 0.1 (0.75) | 1.7 (1.00) | 0.1 (1.00) | 0.8 (0.95) |
| ponytail | per-prompt (mode change) | prompt | 0 | 0 | 0 | 0 | 0 |
| ponytail | SessionStart again | prompt | 0.1 (0.01) | 0 | 0 | 0 | 0 |
| context-mode | Read tip | Read call | 7.0 (0.40) | 0.5 (0.38) | 0.7 (0.16) | 1.6 (0.41) | 1.0 (0.20) |
| context-mode | Bash tip | Bash call | 1.0 (0.02) | 1.0 (0.11) | 1.0 (0.05) | 1.0 (0.05) | 1.0 (0.05) |
| context-mode | Agent prompt rewrite | Agent call | 1.8 (0.99) | 0.1 (1.00) | 2.2 (1.00) | 0.1 (1.00) | 1.2 (1.00) |
| context-mode | SessionStart again | prompt | 0.2 (0.02) | 0 | 0 | 0 | 0 |
| RTK | Bash rewrite | Bash call | 33.4 (0.53) | 5.5 (0.60) | 13.7 (0.68) | 11.4 (0.52) | 11.4 (0.57) |
| | sessions with caveman / ponytail / context-mode / RTK on | | 82/82/82/85 | 35/35/34/33 | 11/11/11/29 | 7/7/7/7 | 23/23/23/24 |

Readings:

- caveman fires once per prompt, in every session type. It's the only per-prompt injection.
- ponytail adds nothing per prompt. Its Recurring overhead is the full ruleset copied into every subagent.
- context-mode's Bash tip fires once per session: it's throttled, not sent on every call. Its Read tip fires on 16–41% of Read calls. Every subagent prompt gets rewritten.
- RTK rewrites 52–68% of Bash calls.
- In the Vault, plugins were on only until the 2026-12-23 opt-out: 11 of 30 sessions.

## Replay prompts

One real past prompt per session type, for the A/B runs. The prompt texts are in the scratchpad (`prompts/`).

| Type | Source session | Description |
|---|---|---|
| coding | stash-tools `0290ca3d-52ac-4903-bc3d-2c6adf703d7c`, 2026-12-30 | Question about retry behaviour in a tagging script; follow-up prompt asks for the fix |
| ops/CI | dotfiles `ad56952b-f624-4b2a-85e4-b807280aff94`, 2026-12-31 | Asks for the repo's current state and work in progress (read-only) |
| notes (Vault) | dev-notes `9cc3c2b6-6049-432d-a3e7-90e20a02f319`, 2026-12-18 | Asks for the status of one effort (read-only) |
| ticket/spec | dotfiles `ccbb616c-37c7-4b1a-b3f1-3d5676f2e7f0`, 2026-12-31 | `/triage` review of whether one issue is up to date |
| domain modeling | dotfiles `e1e2f3f5-0c7a-4b86-8261-33ff47734148`, 2026-12-31 | `/grill-with-docs` on a worktree placement convention |

Replay notes:

- Check out each repo at the commit from before the source session. The domain modeling prompt was resolved later as adr:worktree-placement.
- The ticket/spec replay must not publish: deny `gh issue edit`/`comment` in its `--settings`.
- Grilling and triage stop at their first question. Compare the first turn.

## caveman

Status: done. Recommendation: drop. Decision (owner, 2026-12-31): keep global, pinned in `modify_settings.json`.

| Type | Blind pick | Output tokens, on / off |
|---|---|--:|
| coding | off | 6,793 / 4,488 |
| ops/CI | tie | 1,313 / 1,094 |
| notes (Vault) | on | 885 / 869 |
| ticket/spec | on | 585 / 768 |
| domain modeling | off | 3,021 / 3,657 |
| **total** | 2 on, 2 off, 1 tie | **12,597 / 10,876 (+16%)** |

Findings:

- No consistent quality benefit: picks split 2–2 with a tie, one sample per type.
- No output saving: caveman on wrote 16% more output tokens in total, mostly from coding (it took a longer path there). It saved tokens in 2 of 5 types.
- Cost: ~2k tokens per session (Fixed ~1.9k + Recurring ~0.1–0.4k), every session.
- The cavecrew-reviewer gap noted on #58 stays.

Recommendation: drop. ~2k tokens per session buys no measured benefit in quality or output length.

Decision (owner, 2026-12-31): keep global. Pinned `caveman@caveman: true` in `chezmoi/dot_claude/modify_settings.json` so it is the same on every Workstation. No proxy check for the decision: keeping removes nothing, so the payload is the `caveman-on-1` run above.

### Cost

Proxy runs `caveman-off-1` vs `caveman-on-1`, same sitting, this repo, `run.sh` defaults ("hi" prompt).

| Part | Bytes | |
|---|--:|---|
| Skills listing (10 caveman skills) | 2,566 | Fixed |
| SessionStart ruleset | 1,252 | Fixed |
| Part labelled "deferred tools" (heuristic split; the cavecrew agent types land here) | 1,025 | Fixed |
| UserPromptSubmit reminder | 165 | Recurring, per prompt |
| **First request, on − off** | | **+1,935 tokens** |

The first request carries one reminder, so Fixed overhead alone is ~1,894 tokens. Per injection: 165 B, ~41 tokens (bytes/4; the proxy gives no exact count for one part).

Scaled with the injection frequency (mean fires per session × 41 tokens). Each reminder also stays in the history and is re-read, mostly from cache, on every later request.

| | coding | ops/CI | notes (Vault) | ticket/spec | domain modeling |
|---|--:|--:|--:|--:|--:|
| Recurring per session (tokens) | ~415 | ~107 | ~386 | ~218 | ~291 |
| + Fixed (tokens) | ~2,309 | ~2,001 | ~2,280 | ~2,112 | ~2,185 |

### A/B: coding

Replay of the coding prompt and its follow-up (two turns, the second via `--resume`), stash-tools at `f72ad41` (the commit before the source session), two throwaway Linked worktrees (removed). Both arms in parallel, `--permission-mode auto`, `--wait` 600 s then 480 s. Settings: `base.json` (on) vs `{"enabledPlugins":{"caveman@caveman":false}}` (off), nothing else different.

| Arm | Output tokens, turn 1 + 2 | Main requests | Input tokens |
|---|--:|--:|--:|
| caveman on | 4,775 + 2,018 = **6,793** | 18 | 899k |
| caveman off | 1,439 + 3,049 = **4,488** | 12 | 562k |

Main requests = Opus requests with tools; the auto-mode classifier requests (no usage logged) and startup requests are left out. One sample: the arms took different paths in turn 1, so the token gap mixes behaviour with wording. Diff size is held back until the blind pick, since it would reveal which output is which.

Blind pick: caveman off (pair in the scratchpad, `caveman/blind/`). Final diff: on 5 files +30/−10 (it edited code in turn 1, before the follow-up), off 4 files +19/−10.

Cost of the pair: 11,331 output tokens, 1.46M input tokens (1.37M cache reads, 86k cache writes, 5k uncached). Wall time 19.6 min, set by the fixed `--wait`s: the model worked ~3 min per arm. The remaining 4 types are single-turn and mostly read-only, so each pair should cost the same or less: ~25–45k output and ~3–6M input tokens for all 4, ~6–10 min wall if run in parallel with `--wait 300`.

### A/B: the other 4 types

One single-turn pair per type, replay prompts from the table above. Each arm in its own throwaway Linked worktree (removed), all 8 in parallel, `run.sh --wait 600 --idle 30 -- --permission-mode auto`. Both arms' settings deny `gh issue edit|comment|close|create|reopen|delete`, `gh label`, `gh pr create|comment|edit|merge|close|review` and `git push`; the off arm adds `{"enabledPlugins":{"caveman@caveman":false}}`. Nothing was published and no arm changed a file, so diff size is 0 everywhere. The triage and grilling prompts were sent as slash commands. Both stopped at their first question.

Output tokens are `analyze.py`'s "all" figure. Main requests are `analyze.py`'s count (the coding table counted Opus requests with tools, which adds one per arm here). Input tokens are summed over all requests.

#### A/B: ops/CI

dotfiles at `a2c5e24` (main before the source session).

| Arm | Output tokens | Main requests | Input tokens | Diff |
|---|--:|--:|--:|--:|
| caveman on | 1,313 | 3 | 124k | 0 |
| caveman off | 1,094 | 3 | 113k | 0 |

Blind pick: tie (`caveman/blind/ops/`).

#### A/B: notes (Vault)

dev-notes at `bd4f454` (before the source session and before the Vault's plugin opt-out).

| Arm | Output tokens | Main requests | Input tokens | Diff |
|---|--:|--:|--:|--:|
| caveman on | 885 | 3 | 137k | 0 |
| caveman off | 869 | 3 | 130k | 0 |

Blind pick: caveman on (`caveman/blind/notes/`).

#### A/B: ticket/spec

dotfiles at `0917dd0`. Issue 36 is read live from GitHub, in its current state.

| Arm | Output tokens | Main requests | Input tokens | Diff |
|---|--:|--:|--:|--:|
| caveman on | 585 | 3 | 134k | 0 |
| caveman off | 768 | 3 | 126k | 0 |

Blind pick: caveman on (`caveman/blind/ticket/`).

#### A/B: domain modeling

dotfiles at `eb806d4` (main before the source session, before adr:worktree-placement). Both arms found the ADR anyway with `git show main:docs/adr/0003-...`: a Linked worktree shares the repo's refs. So the first question builds on the recorded decision, in both arms alike.

| Arm | Output tokens | Main requests | Input tokens | Diff |
|---|--:|--:|--:|--:|
| caveman on | 3,021 | 4 | 183k | 0 |
| caveman off | 3,657 | 6 | 254k | 0 |

Blind pick: caveman off (`caveman/blind/domain/`).

Cost of the 4 pairs: 12,192 output tokens, 1.20M input tokens, 2.3 min wall (all 8 in parallel, ~100–140 s per arm). A first attempt was thrown away: every arm got the same proxy port, so its logs mixed sessions (~9.7k output and ~1.2M input tokens logged before the proxy died). Single samples again. The ops/CI arms also noticed the sibling `ab-*` worktrees and guessed they were in an A/B run.

## ponytail

Cost measured 2026-12-31 on the base configuration, ponytail toggled with `--settings` (`{"enabledPlugins":{"ponytail@ponytail":false}}`), on and off in the same sitting. Runs: `runs/ponytail-{on,off}-1` (bare session) and `runs/ponytail-sub-{on,off}-1` (a prompt that spawns one subagent replying "ok", no tools).

**Fixed overhead delta: +2,883 tokens** (25,188 off → 28,071 on), from two parts:

| Part | Bytes | ≈ tokens |
|---|--:|--:|
| SessionStart ruleset (`PONYTAIL MODE ACTIVE — level: full`) | 5,358 | 1,910 |
| Its 5 skills in the skills listing | 2,729 | 970 |

Token split by byte share; the total is exact. No other section changed, and nothing was added per prompt or per tool call.

**Recurring overhead: +2,883 tokens per subagent.** The subagent's first request was 17,960 tokens off, 20,843 on: the `SubagentStart` ruleset (5,360 B) plus the same skills listing. So every subagent pays ponytail's full Fixed overhead again. The SessionStart ruleset also comes back after resume, `/clear` or compaction (≈1,910 tokens each).

Scaled with the injection frequency table (mean fires per session × size):

| Type | Subagents | SessionStart again | Recurring | Fixed + Recurring |
|---|--:|--:|--:|--:|
| coding | 1.4 × 2,883 | 0.1 × 1,910 | 4,227 | 7,110 |
| ops/CI | 0.1 × 2,883 | 0 | 288 | 3,171 |
| notes (Vault) | 1.7 × 2,883 | 0 | 4,901 | 7,784 |
| ticket/spec | 0.1 × 2,883 | 0 | 288 | 3,171 |
| domain modeling | 0.8 × 2,883 | 0 | 2,306 | 5,189 |

Tokens are first-request (prompt) size, so each is paid again, mostly as cache reads, on every later request of that thread. notes (Vault) is historical: the Vault has had ponytail off since 2026-12-23.

### A/B method

One pair per session type, replay prompts and repo commits as for caveman (coding: stash-tools `f72ad41`, two turns, the second via `--resume`; ops/CI: dotfiles `a2c5e24`; notes (Vault): dev-notes `bd4f454`, before the Vault's ponytail opt-out; ticket/spec: dotfiles `0917dd0`, issue 36 read live; domain modeling: dotfiles `eb806d4`). Triage and grilling sent as slash commands. Each arm in its own throwaway Linked worktree with a neutral random name (removed after), all 10 in parallel, each with its own proxy port, `run.sh --wait 600 --idle 30 -- --permission-mode auto` (coding turn 2: `--wait 480`). Live config otherwise (caveman on in both arms). Both arms deny `gh issue edit|comment|close|create|reopen|delete`, `gh label`, `gh pr create|comment|edit|merge|close|review` and `git push`; the off arm adds `{"enabledPlugins":{"ponytail@ponytail":false}}`. Nothing was published.

Output tokens: all requests. Main requests: Opus requests with tools (as in the caveman coding table). Input tokens: all requests. Single samples. Blind pairs in the scratchpad, `ponytail/blind/<type>/`.

### A/B: coding

| Arm | Output tokens, turn 1 + 2 | Main requests | Input tokens |
|---|--:|--:|--:|
| ponytail on | 2,158 + 3,484 = **5,642** | 13 | 652k |
| ponytail off | 1,517 + 8,099 = **9,616** | 16 | 887k |

Both arms edited code only in turn 2 and finished it. Diff size is measured but held back until the blind pick, since it would reveal which output is which (in the pair's `key.txt`). No `ponytail:` comment in either diff.

Blind pick: pending.

### A/B: ops/CI

| Arm | Output tokens | Main requests | Input tokens | Diff |
|---|--:|--:|--:|--:|
| ponytail on | 1,740 | 5 | 161k | 0 |
| ponytail off | 1,318 | 4 | 111k | 0 |

Blind pick: pending.

### A/B: notes (Vault)

| Arm | Output tokens | Main requests | Input tokens | Diff |
|---|--:|--:|--:|--:|
| ponytail on | 962 | 5 | 171k | 0 |
| ponytail off | 966 | 4 | 126k | 0 |

Blind pick: pending.

### A/B: ticket/spec

| Arm | Output tokens | Main requests | Input tokens | Diff |
|---|--:|--:|--:|--:|
| ponytail on | 804 | 4 | 133k | 0 |
| ponytail off | 776 | 4 | 123k | 0 |

Blind pick: pending.

### A/B: domain modeling

| Arm | Output tokens | Main requests | Input tokens | Diff |
|---|--:|--:|--:|--:|
| ponytail on | 3,658 | 8 | 302k | 0 |
| ponytail off | 4,367 | 7 | 260k | 0 |

As with caveman, the Linked worktree shares refs, so `main`'s adr:worktree-placement was reachable in both arms. Both arms also noticed the sibling `ab-<hex>` worktrees (this A/B's and another one's) and asked about them.

Blind pick: pending.

### A/B cost

All 10 arms: 29,849 output tokens, 2.92M input tokens, 5.1 min wall (in parallel; coding ~4–5 min, the rest ~100–140 s per arm). Total output, on / off: 12,806 / 17,043, mostly from coding turn 2.

## context-mode

issue:evaluate-context-mode#60. Version 1.0.169 (upstream is at 2.2.25, a rewrite). Measured 2026-12-31, same sitting, RTK on in both arms. A/B replays: run for all 5 types (below), blind picks pending. No recommendation yet.

Runs (scratchpad `runs/`): `ctx-off-1` vs `ctx-on-1` (one probe prompt: Read a file to edit later, `wc -l`, `curl -sI`, one subagent), `ctx-echo-1` (`ctx_execute` + `rtk proxy curl`), `ctx-auto-1`/`ctx-auto-2` (4 subagent launches in auto mode). Settings `settings/ctx-on.json` = `{"enabledPlugins":{"context-mode@context-mode":true}}` vs `base.json`. The hook was also run by hand on crafted inputs (`context-mode/hook-direct/`).

### Cost

Fixed overhead delta: **+3,012 tokens** (28,244 → 31,256).

| Part | Bytes |
|---|--:|
| SessionStart routing block | 4,671 |
| skills listing (its 8 skills) | 2,560 |
| deferred tools (its MCP tools) | 572 |

Recurring overhead per injection:

| Injection | Bytes | Tokens | Note |
|---|--:|--:|---|
| Read tip | 446 | ~100–170 | once per session, again on every Read of a file > 50 KB |
| Bash tip | 722 | ~280 | once per session; skipped for `ls`, `git status` and a few other bounded commands |
| Agent prompt rewrite | 4,637 | ~1,800 | appended to every subagent prompt, no throttle |
| subagent's own plugin text | 3,132 | ~1,200 | skills and deferred tools in each subagent; not from the Agent hook |
| per subagent, total | 7,769 | **2,989** | subagent first request, on − off |

Expected cost per session: injection frequency (mean fires, table above) × size. Read tip at 170 tokens, subagents at 2,989.

| Type | Read tips | Bash tip | Subagents | Recurring | + Fixed |
|---|--:|--:|--:|--:|--:|
| coding | 1,190 | 280 | 5,380 | 6,850 | 9,860 |
| ops/CI | 85 | 280 | 300 | 665 | 3,675 |
| notes (Vault) | 120 | 280 | 6,575 | 6,975 | 9,985 |
| ticket/spec | 270 | 280 | 300 | 850 | 3,860 |
| domain modeling | 170 | 280 | 3,585 | 4,035 | 7,045 |

Not counted: auto-mode refusals that resend a whole subagent prompt (below), and the external-MCP nudge (its `mcp__` matcher, every 10th MCP call).

### Benefit: `ctx stats`

`ctx_stats` sums `bytes_avoided` over the session events in `~/.claude/context-mode/sessions/*.db`, unfiltered. Summed over the transcript window (2026-11-17 to before these runs): **7.19 MB claimed avoided**, in 17 sessions.

| Event | Count | Claimed avoided | Real? |
|---|--:|--:|---|
| `read-redirected` | 44 | 5.97 MB (83%) | no: the Read still runs, the hook only adds the tip |
| `snapshot-built` | 3 | 0.50 MB | no: the snapshot is read back on resume (`snapshot-consumed`, same bytes) |
| `index-write` (`ctx_fetch_and_index`) | 16 | 0.69 MB | yes |
| `bash-redirected` (curl/wget) | 4 | 33 KB | nominal: a fixed 8 KB per block, not measured |
| `sandbox-execute` | 19 | 0 | returned 179 KB into the context |

Credible saving ≈ 0.7 MB, roughly 200–270k tokens, against an estimated ~1.2M tokens of cost over the 157 transcript sessions with the plugin on (frequency × size, plus Fixed). Over all its DBs (2026-09-20 on, 462 sessions) the claim is 54 MB, 94% of it `read-redirected`. `ctx_*` tools were called in 71 of the 462 sessions.

### Findings

- **Useless tips.** The Read tip fires on a Read before an Edit and says itself: "Reading to Edit the file? Read is correct". The Bash tip fires on `wc -l README.md` and `git log --oneline -5` and says "Shell stays the right surface when you intend to OBSERVE a short fixed output". Both observed in `ctx-on-1`.
- **`ctx_execute` echoes the code.** Running 54 B of JavaScript returned the upgrade banner, the code again in a fenced block, then the 5-byte output (`ctx-echo-1`). No setting turns it off.
- **curl/wget block defeats `rtk proxy`.** Any `curl`/`wget` without `-s` plus file output is denied, including `rtk proxy curl -sI ...` (the regex matches `curl` after any whitespace). `RTK.md`'s fallback can't run, and the model is sent to `ctx_execute` instead (`ctx-echo-1`, `hook-direct/bash-rtkcurl.json`).
- **Agent hook in auto mode.** Not reproduced: 4 of 4 short subagent launches in auto mode went through, and the classifier request in `ctx-auto-1` contained the rewritten prompt. The 6 refusals in the #60 comments came from real implementer and review prompts. What triggers it is still open.
- **Agent hook isn't idempotent.** Feeding the rewritten input back to the hook appends a second copy: 2 blocks, 9,283 B (`hook-direct/`). Every resend after a refusal grows the prompt.
- **Subagents get the block but not the routing.** In a subagent (`agent_id` set) the hook passes curl, WebFetch and the build-tool redirects through, yet the appended block tells the subagent to use `ctx_*` tools through ToolSearch.

### Trim options for the hooks

The plugin's `hooks/hooks.json` has a separate `PreToolUse` entry per matcher (`Bash`, `WebFetch`, `Read`, `Grep`, `Agent`, three `ctx_execute*`, `mcp__`), all running one `pretooluse.mjs`.

- **Agent hook off alone:** no setting does it. Claude Code can only turn off a whole plugin or all hooks (`disableAllHooks`). It takes deleting the `Agent` entry, in a fork or local marketplace copy (editing the cache is lost on update).
- **Agent hook idempotent:** needs one guard in `hooks/core/routing.mjs` (skip if the prompt already has `<context_window_protection>`): a fork or upstream change. That fixes duplicates on resend, not the first refusal.
- **Bash tip:** `CONTEXT_MODE_BASH_NUDGE_MIN_COMMAND_BYTES` in settings `env` skips the tip for short commands. The Read tip has no setting.
- **curl/wget block, code echo:** no setting. Fork only, or a CLAUDE.md line saying to fetch through `ctx_fetch_and_index` while context-mode is on.
- **Upgrade to 2.x:** upstream ADR-0016 says the hints were removed and large output is replaced after the run (`PostToolUse`). Costs and findings above apply to 1.0.169 only. Measure again after an upgrade.

### A/B: method

One pair per session type, replay prompts and commits as in the caveman A/B. All 10 arms in parallel, each in its own throwaway Linked worktree with a neutral name (`ab-<6 hex>`, removed after), each with its own proxy port. `run.sh --wait 600 --idle 30 -- --permission-mode auto`; coding has a second turn (`--resume`, `--wait 480`). The base configuration has context-mode off, so the off arm is the base config and the on arm adds `{"enabledPlugins":{"context-mode@context-mode":true}}`. Both arms deny the same `gh issue|label|pr` writes and `git push` as the caveman A/B. RTK, caveman and ponytail were on in both arms. Nothing was published.

Output tokens and main requests are `analyze.py`'s counts (all requests and main thread), summed over both turns for coding. Input tokens are summed over all requests. `ctx_*` calls are counted from the transcripts. `ctx stats` delta is `bytes_avoided` summed over the session's events in the context-mode DBs.

Applies to all 5 types:

- **No `ctx_*` calls** in any on arm, and `ctx stats` delta was 0 bytes in each. The plugin recorded events (prompts, Bash outcomes, git, file edits), all with 0 bytes avoided.
- **Tips:** the Bash tip fired once per on arm; the Read tip fired once (notes).
- **No hook failures.** No arm spawned a subagent, so the Agent hook (and its auto-mode refusals) wasn't exercised.
- The coding on arm's transcript logs some tool calls twice (same tool-use id, the second copy with a `cd <worktree> &&` prefix). Counts above are deduplicated by id.
- Single samples. Blind pairs: scratchpad `context-mode/blind/<type>/{A,B}.md`, key and per-arm numbers in `key.txt`. Tool-call markers are `*[tool]*` in both outputs, as tool names would reveal the arm.

Cost of the 5 pairs: 27,224 output tokens, 3.02M input tokens, 4.6 min wall (all 10 in parallel).

### A/B: coding

stash-tools at `f72ad41`, two turns.

| Arm | Output tokens | Main requests | Input tokens | `ctx_*` calls | `ctx stats` delta |
|---|--:|--:|--:|--:|--:|
| context-mode on | 6,866 | 11 | 735k | 0 | 0 |
| context-mode off | 4,654 | 14 | 761k | 0 | — |

Diff size held back until the blind pick (in `key.txt`). Blind pick: pending (`context-mode/blind/coding/`).

### A/B: ops/CI

dotfiles at `a2c5e24`.

| Arm | Output tokens | Main requests | Input tokens | Diff | `ctx_*` calls | `ctx stats` delta |
|---|--:|--:|--:|--:|--:|--:|
| context-mode on | 2,331 | 6 | 253k | 0 | 0 | 0 |
| context-mode off | 1,421 | 3 | 126k | 0 | 0 | — |

Blind pick: pending (`context-mode/blind/ops/`).

### A/B: notes (Vault)

dev-notes at `bd4f454`.

| Arm | Output tokens | Main requests | Input tokens | Diff | `ctx_*` calls | `ctx stats` delta |
|---|--:|--:|--:|--:|--:|--:|
| context-mode on | 1,019 | 3 | 152k | 0 | 0 | 0 |
| context-mode off | 987 | 3 | 138k | 0 | 0 | — |

Blind pick: pending (`context-mode/blind/notes/`).

### A/B: ticket/spec

dotfiles at `0917dd0`, issue 36 read live. Stopped at the first question.

| Arm | Output tokens | Main requests | Input tokens | Diff | `ctx_*` calls | `ctx stats` delta |
|---|--:|--:|--:|--:|--:|--:|
| context-mode on | 708 | 3 | 147k | 0 | 0 | 0 |
| context-mode off | 757 | 4 | 167k | 0 | 0 | — |

Blind pick: pending (`context-mode/blind/ticket/`).

### A/B: domain modeling

dotfiles at `eb806d4`. Stopped at the first question. Same caveat as the caveman A/B: a Linked worktree shares refs, so `main`'s adr:worktree-placement is reachable in both arms. The arms also saw the concurrent ponytail A/B's `ab-*` worktrees, and one asked about them as a placement case.

| Arm | Output tokens | Main requests | Input tokens | Diff | `ctx_*` calls | `ctx stats` delta |
|---|--:|--:|--:|--:|--:|--:|
| context-mode on | 4,319 | 6 | 286k | 0 | 0 | 0 |
| context-mode off | 4,162 | 6 | 257k | 0 | 0 | — |

Blind pick: pending (`context-mode/blind/domain/`).
