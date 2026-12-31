#!/usr/bin/env python3
"""Summarise one proxy run, or diff two, by section.

    analyze.py RUN            # one run
    analyze.py RUN_A RUN_B    # B minus A (e.g. A = plugin off, B = plugin on)
    analyze.py --subagent N RUN [RUN_B]   # the same for the N-th subagent thread

RUN is a directory of proxy logs (<stamp>_anthropic.request.txt + .md), as
written by run.sh. Fixed overhead comes from the run's first main request:
system-prompt sections, tool definitions, and the reminders in its first user
messages (deferred tools, skills listing, hook text, memory). Recurring
overhead comes from its last main request: every injected part (reminder,
hook text) after the first request's messages, grouped by its first line, so a reminder re-injected per prompt
or per tool call shows up as one key with a count. Output tokens are totalled over
all requests, by thread (main, subagents, other).
"""
import json, re, sys
from collections import Counter
from pathlib import Path

REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
# Claude Code 2.1.352 sends hook text, deferred tools, skills listing etc. as one
# plain-text system-role message; a paragraph starting like this begins a new part.
# ponytail: heuristic split; a missed start only merges two labels, totals stay exact.
PART_START = re.compile(r"\S+ hook (success|additional context):|The following |# Environment|"
                        r"# MCP Server Instructions|You are powered by|Today's date|As you answer|\[[A-Z]|<[a-z]")


def load_all(d):
    """Every request of a run, in order, as {"name", "json", "tokens", "output", "kind"}.

    kind: "main" (thread of the first request with tools), "subagent N" (N-th other
    first message seen with tools), or "other" (startup Haiku, summaries, prompt suggestions).
    tokens: billed input tokens; output: output tokens (both from the .md, None if missing).
    """
    reqs, threads = [], {}
    for f in sorted(Path(d).glob("*.request.txt")):
        j = json.loads(f.read_text())
        last = j.get("messages", [{}])[-1].get("content")
        if not j.get("tools") or isinstance(last, str) and last.startswith("[SUGGESTION MODE"):
            kind = "other"
        else:
            kind = threads.setdefault(_first(j), f"subagent {len(threads)}" if threads else "main")
        md = f.with_name(f.name.replace(".request.txt", ".md"))
        md = md.read_text() if md.exists() else ""
        m = re.search(r"\*\*([\d,]+) input tokens\*\*", md)
        u = re.search(r"\*\*usage\*\*: (\{.*\})", md)
        reqs.append({"name": f.name, "json": j, "kind": kind, "tokens": int(m[1].replace(",", "")) if m else None,
                     "output": json.loads(u[1]).get("output_tokens") if u else None})
    return reqs


def load_run(d, kind="main"):
    """The requests of one thread of a run (see load_all)."""
    return [r for r in load_all(d) if r["kind"] == kind]


def _first(j):
    """A request's first message, by role and text: its cache_control marker moves between
    requests, and a one-block content list turns into a plain string."""
    m = j["messages"][0]
    return m.get("role"), tuple(_texts(m.get("content")))


def _key(text):
    body = text.removeprefix("<system-reminder>").strip()
    line = re.sub(r"\s+", " ", body.splitlines()[0] if body else "")
    return re.sub(r"\d+(\.\d+)?", "N", line)[:70]


def _texts(content):
    if isinstance(content, str):
        yield content
        return
    for b in content or []:
        if b.get("type") == "text":
            yield b.get("text", "")
        elif b.get("type") == "tool_result":
            yield from _texts(b.get("content"))


def _parts(msg):
    """(key, bytes) of the injected parts of one message; key None = prompt or tool output."""
    for b in msg.get("content") if isinstance(msg.get("content"), list) else []:
        if b.get("type") == "tool_addition":
            yield "tool_addition:" + b["tool"]["definition"]["name"], len(json.dumps(b).encode())
    for text in _texts(msg.get("content")):
        for r in REMINDER.findall(text):
            yield _key(r), len(r.encode())
        rest = REMINDER.sub("", text).strip()
        if not rest:
            continue
        if msg.get("role") != "system":
            yield None, len(rest.encode())
            continue
        key = None
        paras = rest.split("\n\n")
        for i, para in enumerate(paras):
            if key is None or PART_START.match(para):
                key = _key(para)
            yield key, len(para.encode()) + 2 * (i < len(paras) - 1)


def sections(req):
    """Bytes per section of a request's Fixed overhead."""
    out = Counter()
    system = req.get("system") or []
    for block in [system] if isinstance(system, str) else system:
        text = block if isinstance(block, str) else block.get("text", "")
        head = "(preamble)"
        for line in text.splitlines(keepends=True):
            if line.startswith("# "):
                head = line.strip()
            out["system:" + head] += len(line.encode())
    for t in req.get("tools", []):
        out["tool:" + t.get("name", "?")] = len(json.dumps(t).encode())
    for m in req["messages"]:
        for k, n in _parts(m):
            out["msg:" + (k or "(prompt)")] += n
    return out


def recurring(first, last):
    """{key: {"count", "bytes"}} for every part injected after the first request."""
    out = {}
    for m in last["messages"][len(first["messages"]):]:
        seen = set()
        for k, n in _parts(m):
            if k is None:
                continue
            e = out.setdefault(k, {"count": 0, "bytes": 0})
            e["count"] += k not in seen  # a part split into paragraphs counts once
            seen.add(k)
            e["bytes"] += n
    return out


def _table(rows, head):
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(str(c) for c in r) + " |")
    print()


def _requests(run):
    rows, prev = [], {}
    for i, r in enumerate(run):
        rec = recurring(run[0]["json"], r["json"])
        new = [f"{k} ×{v['count'] - prev.get(k, {}).get('count', 0)}" for k, v in rec.items()
               if v["count"] > prev.get(k, {}).get("count", 0)]
        delta = r["tokens"] - run[i - 1]["tokens"] if i and r["tokens"] and run[i - 1]["tokens"] else ""
        rows.append((i + 1, r["tokens"], delta, "; ".join(new)))
        prev = rec
    return rows


def _output(reqs):
    tot = Counter()
    for r in reqs:
        tot[r["kind"].split()[0]] += r["output"] or 0
    return f"Output tokens: {tot['main']} main, {tot['subagent']} subagents, {tot['other']} other, {tot.total()} all"


def main(args):
    kind = "main"
    if args[:1] == ["--subagent"]:
        kind, args = f"subagent {args[1]}", args[2:]
    runs = []
    for d in args:
        reqs = load_all(d)
        run = [r for r in reqs if r["kind"] == kind]
        if not run:
            sys.exit(f"{d}: no {kind} requests")
        runs.append(run)
        f = run[0]["json"]
        print(f"## {d}\n\nFixed overhead: {run[0]['tokens']} tokens, {len(f['tools'])} tools, "
              f"{len(run)} {kind} requests\n\n{_output(reqs)}\n")
        _table(_requests(run), ["req", "tokens", "Δ", "new reminders"])
    fixed = [sections(r[0]["json"]) for r in runs]
    rec = [recurring(r[0]["json"], r[-1]["json"]) for r in runs]
    if len(runs) == 1:
        _table(sorted(fixed[0].items(), key=lambda kv: -kv[1]), ["section", "bytes"])
        _table([(k, v["count"], v["bytes"]) for k, v in sorted(rec[0].items(), key=lambda kv: -kv[1]["bytes"])],
               ["recurring reminder", "count", "bytes"])
        return
    a, b = fixed
    print(f"## Fixed overhead, B − A: {runs[1][0]['tokens'] - runs[0][0]['tokens']:+} tokens\n")
    rows = [(k, a[k], b[k], b[k] - a[k]) for k in sorted(a.keys() | b.keys()) if a[k] != b[k]]
    _table(sorted(rows, key=lambda r: -abs(r[3])), ["section", "A bytes", "B bytes", "Δ"])
    print("## Recurring overhead (last request), B − A\n")
    z = {"count": 0, "bytes": 0}
    rows = [(k, rec[0].get(k, z)["count"], rec[1].get(k, z)["count"],
             rec[1].get(k, z)["bytes"] - rec[0].get(k, z)["bytes"]) for k in sorted(rec[0].keys() | rec[1].keys())]
    _table([r for r in sorted(rows, key=lambda r: -abs(r[3])) if r[3]], ["reminder", "A count", "B count", "Δ bytes"])


if __name__ == "__main__":
    if len(sys.argv) - 2 * (sys.argv[1:2] == ["--subagent"]) not in (2, 3):
        sys.exit(__doc__)
    main(sys.argv[1:])
