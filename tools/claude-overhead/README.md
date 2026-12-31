# claude-overhead

Measures Claude Code's **Fixed overhead** and **Recurring overhead** (GLOSSARY.md) through a logging proxy. Method and history: `docs/solutions/tooling-decisions/measure-claude-code-fixed-overhead.md`. Findings: `docs/plugin-evaluation.md`.

| File | Does |
|---|---|
| `run.sh` | One interactive session through the proxy: `run.sh --settings FILE --name NAME [--prompt FILE] [--wait SECS] [--cwd DIR] [-- claude args]` |
| `session.exp` | The `expect` driver `run.sh` calls: waits for MCP servers, pastes the prompt, runs `/context`, exits |
| `analyze.py` | `analyze.py RUN` summarises a run; `analyze.py RUN_A RUN_B` diffs B − A by section (system prompt, tools, injected parts) and Recurring overhead, with per-request token deltas |
| `count-injections.py` | Counts recurring injections per past session, by session type, from `~/.claude/projects` transcripts |
| `test_analyze.py` | The one check for `analyze.py`: `python3 tools/claude-overhead/test_analyze.py` |

## The proxy stays out of the repo

It sees credentials and full prompts, and its logs hold prompt content. Get it from the [gist](https://gist.github.com/mattpocock/5b3d76ea21f5f698aefded47a9cea3b1), read it in full, and put it at `<Main checkout>/.scratch/plugin-eval/proxy/proxy.mjs` (`.scratch/` is gitignored; `SCRATCH=` overrides the location). Patch two lines:

```js
const LOG_DIR = process.env.LOG_DIR ?? path.join(HERE, "logs");   // run.sh gives each run its own dir
http.createServer(handle).listen(PORT, "127.0.0.1", () => {        // upstream listens on all interfaces
```

`run.sh` starts the proxy on a random port (`PORT=` overrides) with `LOG_DIR=$SCRATCH/runs/NAME`, so runs can go in parallel, and stops it afterwards.

## Notes

- Toggle a plugin for one run with `--settings`, never `chezmoi apply`: `{"enabledPlugins": {"caveman@caveman": false}}`. Checked: it adds and removes the plugin's hook text, skills and MCP tools.
- Run in a trusted directory (this repo or a Linked worktree), or the trust dialog eats the prompt.
- `--wait` is how long the session may work on the prompt before `/context` and exit. A replay with tool calls needs minutes, not the default 30 s, and permissions that let it run unattended (pass `-- --permission-mode ...`).
- `analyze.py` labels injected parts by their first line. Claude Code 2.1.352 sends hook text, skills listing and deferred tools as one plain-text system message, split heuristically, so two parts can share a label; byte totals and token counts stay exact.
- `analyze.py` keeps main-thread requests only (same first message). Subagent requests, the startup Haiku request and prompt-suggestion requests are skipped.
