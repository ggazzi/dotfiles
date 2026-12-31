#!/usr/bin/env python3
"""The one check for analyze.py: run `python3 tools/claude-overhead/test_analyze.py`."""
import json, tempfile
from pathlib import Path

import analyze

CAVEMAN_TEXT = "UserPromptSubmit hook additional context: CAVEMAN MODE ACTIVE (full)."
CAVEMAN = f"<system-reminder>\n{CAVEMAN_TEXT}\n</system-reminder>"  # older shape
TIP = "<system-reminder>\nPreToolUse:Bash hook additional context: <context_guidance> tip </context_guidance>\n</system-reminder>"


def request(messages, tools=("Bash", "Read")):
    return {
        "model": "claude-opus-5-5",
        "system": [{"type": "text", "text": "intro\n# Tone\nbe nice\n# Tools\nuse them"}],
        "tools": [{"name": n, "description": "d" * 10} for n in tools],
        "messages": messages,
    }


def write_run(d, reqs, tokens):
    # Same file layout as the proxy: <stamp>_anthropic.request.txt + .md with the usage line.
    for i, (r, t) in enumerate(zip(reqs, tokens)):
        stem = Path(d, f"2026-01-01T00-00-0{i}_anthropic")
        stem.with_suffix(".request.txt").write_text(json.dumps(r))
        stem.with_suffix(".md").write_text(f"**{t:,} input tokens** billed for this request\n")


first = {"role": "user", "content": [{"type": "text", "text": "<system-reminder>\nAs you answer\n</system-reminder>"}, {"type": "text", "text": "hi"}]}
# Claude Code 2.1.352 sends hook text, skills listing etc. as a plain-text system-role message.
boot = {"role": "system", "content": [{"type": "text", "text": "SessionStart:startup hook success: PONYTAIL MODE\n# Ponytail\nrules\n\nThe following skills are available:\n- tdd"}]}
later = [
    {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {}}]},
    {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}, {"type": "text", "text": TIP}]},
    {"role": "user", "content": [{"type": "text", "text": CAVEMAN}, {"type": "text", "text": "next"}]},
    {"role": "user", "content": "again"},
    {"role": "system", "content": CAVEMAN_TEXT},
]
suggestion = {"role": "user", "content": "[SUGGESTION MODE: Suggest what the user might type]"}
haiku = {"model": "claude-haiku-4-5", "messages": [first]}

with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
    write_run(a, [haiku, request([first, boot]), request([first, boot] + later), request([first, boot] + later + [suggestion])], [10, 1000, 1500, 1600])
    write_run(b, [request([first, boot], tools=("Bash",)), request([first, boot] + later[:2])], [900, 1100])
    A, B = analyze.load_run(a), analyze.load_run(b)

    # Haiku housekeeping and prompt-suggestion requests are skipped; tokens come from the .md usage line.
    assert [r["tokens"] for r in A] == [1000, 1500], A

    fixed = analyze.sections(A[0]["json"])
    assert fixed["tool:Read"] > 0 and "tool:Read" not in analyze.sections(B[0]["json"])
    assert {"system:# Tone", "system:# Tools"} <= fixed.keys(), fixed.keys()
    assert any("PONYTAIL" in k for k in fixed) and any("skills are available" in k for k in fixed), fixed.keys()

    rec_a, rec_b = analyze.recurring(A[0]["json"], A[-1]["json"]), analyze.recurring(B[0]["json"], B[-1]["json"])
    cav = [k for k in rec_a if "CAVEMAN" in k]
    assert len(cav) == 1 and rec_a[cav[0]]["count"] == 2 and cav[0] not in rec_b, rec_a
    assert rec_a[cav[0]]["bytes"] == len(CAVEMAN.encode()) + len(CAVEMAN_TEXT.encode())
    tip = [k for k in rec_b if "context_guidance" in k]
    assert len(tip) == 1 and rec_b[tip[0]]["count"] == 1, rec_b
    # The first request's messages are Fixed overhead, not Recurring; tool results and prompts are work.
    assert set(rec_a) == set(cav) | set(tip), rec_a

print("ok")
