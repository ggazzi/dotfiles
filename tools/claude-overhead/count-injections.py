#!/usr/bin/env python3
"""Count how often each recurring injection fired per past session, by session type.

    count-injections.py [--tsv OUT] [PROJECTS_DIR]   # default ~/.claude/projects

Reads Claude Code transcripts (a session = <id>.jsonl plus <id>/subagents/*.jsonl),
classifies each interactive session by type, and counts the hook injections of
caveman, ponytail, context-mode and RTK. The counts scale the per-injection
Recurring overhead that analyze.py measures; transcripts give no exact sizes.
Prints only ids and counts, never prompt text. --tsv writes one row per session.
"""
import glob, json, os, re, statistics, sys
from collections import Counter

CODE = re.compile(r"\.(py|ts|mts|js|mjs|svelte|html|css|swift|sh|go|rs|lua|nix|toml|ya?ml|tmpl|json)$")
TYPES = ["coding", "ops/CI", "notes (Vault)", "ticket/spec", "domain modeling"]
# (plugin, counter, denominator) rows of the frequency table.
ROWS = [
    ("caveman", "caveman_prompt", "prompts"),
    ("ponytail", "ponytail_subagent", "subagents"),
    ("ponytail", "ponytail_prompt", "prompts"),
    ("caveman", "caveman_ss_again", "prompts"),
    ("ponytail", "ponytail_ss_again", "prompts"),
    ("context-mode", "ctx_ss_again", "prompts"),
    ("context-mode", "ctx_tip_read", "read"),
    ("context-mode", "ctx_tip_bash", "bash"),
    ("context-mode", "ctx_agent_rewrite", "agent"),
    ("RTK", "rtk_rewrite", "bash"),
]
ON = {"caveman": "caveman_on", "ponytail": "ponytail_on", "context-mode": "ctx_on", "RTK": "rtk_on"}


def records(path):
    for line in open(path, errors="replace"):
        try:
            yield json.loads(line)
        except ValueError:
            pass


def classify(s):
    """First matching rule wins. ponytail: keyword heuristic, hand-check the replay picks."""
    skills = {k.split(":")[-1] for k in s["skills"]}
    code_edits = sum(1 for e in s["edits"] if CODE.search(e))
    if skills & {"implement", "implement-spec", "tdd"} or code_edits >= 10:
        return "coding"
    if skills & {"grilling", "domain-modeling", "grill-with-docs"}:
        return "domain modeling"
    if skills & {"to-spec", "to-tickets", "to-issues", "to-prd", "triage"} or s["issue_writes"] >= 3:
        return "ticket/spec"
    if s["project"].endswith("-dev-notes"):
        return "notes (Vault)"
    if code_edits >= 3:
        return "coding"
    return "ops/CI"


def session(main):
    sid = os.path.basename(main)[:-6]
    files = [main] + sorted(glob.glob(os.path.join(os.path.dirname(main), sid, "subagents", "*.jsonl")))
    s = dict(project=os.path.basename(os.path.dirname(main)), session=sid, date=None, entry=None,
             skills=Counter(), edits=[], issue_writes=0, c=Counter())
    c = s["c"]
    c["subagents"] = len(files) - 1
    for i, f in enumerate(files):
        for d in records(f):
            if i == 0:
                s["date"] = s["date"] or (d.get("timestamp") or "")[:10]
                s["entry"] = s["entry"] or d.get("entrypoint")
            m = d.get("message") or {}
            if i == 0 and d.get("type") == "user" and not d.get("isMeta"):
                t = m.get("content")
                if isinstance(t, list):
                    t = " ".join(b.get("text", "") for b in t if isinstance(b, dict) and b.get("type") == "text")
                if isinstance(t, str) and t.strip() and "<local-command" not in t:
                    cmds = re.findall(r"<command-name>/?([^<]+)</command-name>", t)
                    s["skills"].update(x.strip() for x in cmds)
                    if "clear" not in cmds:
                        c["prompts"] += 1
            for b in m.get("content") or [] if d.get("type") == "assistant" else []:
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                name, inp = b.get("name"), b.get("input") or {}
                c[{"Bash": "bash", "Read": "read", "Agent": "agent", "Task": "agent"}.get(name, "other_tools")] += 1
                if name == "Skill":
                    s["skills"][str(inp.get("skill"))] += 1
                if name in ("Edit", "Write", "MultiEdit"):
                    s["edits"].append(str(inp.get("file_path", "")))
                if name == "Bash" and re.search(r"gh issue (create|edit)", str(inp.get("command"))):
                    s["issue_writes"] += 1
            a = d.get("attachment") or {}
            if a.get("hookEvent"):
                hook(s, a)
    for p, ss in (("caveman", "caveman_ss"), ("ponytail", "ponytail_ss"), ("ctx", "ctx_ss")):
        c[f"{p}_on"] = int(c[ss] > 0)
        c[f"{p}_ss_again"] = max(c[ss] - 1, 0)  # re-injected on resume, /clear or compaction
    s["type"] = classify(s)
    return s


def hook(s, a):
    c, ev, name = s["c"], a["hookEvent"], a.get("hookName", "")
    text = a.get("content")
    text = " ".join(map(str, text)) if isinstance(text, list) else str(text or "")
    text += str(a.get("stdout") or "")
    cmd = str(a.get("command") or "")
    if "rtk hook claude" in cmd:
        c["rtk_on"] = 1
    # A hook's additionalContext is logged twice, as hook_success (in stdout JSON) and as
    # hook_additional_context, under different ids: count only the latter for it.
    if a.get("type") == "hook_success" and "additionalContext" in str(a.get("stdout")):
        return

    def fire(counter):
        c[counter] += 1
    if ev == "SessionStart":
        if "CAVEMAN MODE ACTIVE" in text: fire("caveman_ss")
        if "PONYTAIL MODE" in text: fire("ponytail_ss")
        if "context_window_protection" in text: fire("ctx_ss")
    elif ev == "UserPromptSubmit":
        if "CAVEMAN" in text: fire("caveman_prompt")
        if "PONYTAIL" in text: fire("ponytail_prompt")
    elif ev == "SubagentStart" and "PONYTAIL" in text:
        fire("ponytail_subagent")
    elif ev == "PreToolUse":
        if "RTK auto-rewrite" in text:
            fire("rtk_rewrite")
        elif "<context_guidance>" in text:
            fire("ctx_tip_read" if name == "PreToolUse:Read" else "ctx_tip_bash" if name == "PreToolUse:Bash" else "ctx_tip_other")
        elif name == "PreToolUse:Agent" and "updatedInput" in text and "pretooluse.mjs" in cmd:
            fire("ctx_agent_rewrite")


def main(argv):
    tsv = None
    if argv[:1] == ["--tsv"]:
        tsv, argv = argv[1], argv[2:]
    root = argv[0] if argv else os.path.expanduser("~/.claude/projects")
    sessions = [session(m) for m in sorted(glob.glob(os.path.join(root, "*", "*.jsonl")))]
    # Interactive sessions that did some work; drops `claude -p` and the proxy's "hi" runs.
    sessions = [s for s in sessions if s["entry"] == "cli" and s["c"]["prompts"] and
                s["c"]["bash"] + s["c"]["read"] + s["c"]["agent"] + s["c"]["other_tools"]]
    if tsv:
        keys = sorted({k for s in sessions for k in s["c"]})
        with open(tsv, "w") as out:
            print("project\tsession\tdate\ttype\t" + "\t".join(keys), file=out)
            for s in sessions:
                print(f"{s['project']}\t{s['session']}\t{s['date']}\t{s['type']}\t" +
                      "\t".join(str(s["c"][k]) for k in keys), file=out)
    dates = sorted(s["date"] for s in sessions)
    print(f"{len(sessions)} sessions, {dates[0]} to {dates[-1]}\n")
    print("| type | sessions | prompts | Bash | Read | Agent | subagents |")
    print("|---|--:|--:|--:|--:|--:|--:|")
    for t in TYPES:
        g = [s["c"] for s in sessions if s["type"] == t]
        med = lambda k: statistics.median([x[k] for x in g]) if g else 0
        print(f"| {t} | {len(g)} | " + " | ".join(f"{med(k):g}" for k in ("prompts", "bash", "read", "agent", "subagents")) + " |")
    print("\nCell: mean fires per session (fires per unit, sum/sum), over sessions with the plugin on.\n")
    print("| plugin | injection | unit | " + " | ".join(TYPES) + " |")
    print("|---|---|---|" + "--:|" * len(TYPES))
    for plugin, k, per in ROWS:
        cells = []
        for t in TYPES:
            g = [s["c"] for s in sessions if s["type"] == t and s["c"][ON[plugin]]]
            d = sum(x[per] for x in g)
            cells.append(f"{statistics.mean(x[k] for x in g):.1f} ({sum(x[k] for x in g) / d:.2f})" if d else "–")
        print(f"| {plugin} | {k} | {per} | " + " | ".join(cells) + " |")
    print("| | sessions with plugin on | | " + " | ".join(
        "/".join(str(sum(1 for s in sessions if s["type"] == t and s["c"][ON[p]])) for p in ON) for t in TYPES) +
        " |\n\n(caveman/ponytail/context-mode/RTK)")

if __name__ == "__main__":
    main(sys.argv[1:])
