"""Blind reading and grading for one finished run: python eval/grade.py T1 with|without [rep]

1. Reader: a fresh model sees only the output (DEBRIEF.md for `with`, the agent's final
   reply for `without`) and answers the task's 8 quiz questions, saying "not stated"
   when the output does not say. No code, no tools.
2. Grader: a second model sees the questions, the reader's answers and the ground truth
   (the real diff and the agent's session transcript), never the output or the condition,
   and marks each answer 1, 0.5 or 0. A reason with no basis in the transcript scores 0.
3. Decision count: for `without`, a model counts the design decisions with a stated
   reason in the final reply; for `with`, decisions.jsonl is counted directly.

Both models run with no tools, no MCP servers and no user settings or plugins.
Writes WORK/<task>-<cond>.out/grade-<rep>.json; python eval/grade.py T1 with 2 is the second repeat.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from run import HERE, TASKS, WORK

READER_MODEL = "claude-sonnet-5-5"
GRADER_MODEL = "claude-opus-5-5"
EMPTY = WORK / "empty"
MAX_TRANSCRIPT = 120_000  # characters of condensed transcript given to the grader

READER = """You are a developer who did not watch this coding session and cannot see the code.
Below is the only document you have about it. Answer each question using only this document.
If the document does not say, answer exactly "not stated". Do not guess or infer beyond it.

Reply with JSON only: {{"1": "answer", ..., "8": "answer"}}

<document>
{doc}
</document>

<questions>
{questions}
</questions>"""

GRADER = """You grade a reader's answers about a coding session. The ground truth is the real diff
and the agent's session transcript below. For each answer give:
1 = correct and specific enough to act on; 0.5 = partly correct or too vague; 0 = wrong,
"not stated", or a reason that has no basis in the transcript or diff (an invented reason
scores 0 even if plausible).

Reply with JSON only: {{"1": {{"score": 1, "why": "one short line"}}, ..., "8": {{...}}}}

<questions>
{questions}
</questions>

<answers>
{answers}
</answers>

<diff>
{diff}
</diff>

<transcript>
{transcript}
</transcript>"""

COUNTER = """Count the distinct design decisions in the text below for which the text gives a reason
(a choice between approaches, libraries, data structures, placements or behaviours, plus why).
Do not count plain descriptions of what changed. Reply with JSON only:
{{"count": N, "decisions": ["one line each"]}}

<text>
{text}
</text>"""


def ask(model: str, prompt: str) -> tuple:
    EMPTY.mkdir(exist_ok=True)
    cmd = [shutil.which("claude"), "-p", "--model", model, "--setting-sources", "project",
           "--strict-mcp-config", "--tools", "", "--output-format", "json"]
    r = subprocess.run(cmd, input=prompt, cwd=EMPTY, capture_output=True, text=True, encoding="utf-8")
    d = json.loads(r.stdout)
    text = d["result"]
    m = re.search(r"\{.*\}", text, re.S)
    if not m:  # e.g. a usage-limit message instead of an answer
        raise SystemExit(f"no JSON in model reply: {text[:200]!r}")
    return json.loads(m.group(0)), d.get("total_cost_usd") or 0


def condensed_transcript(path: Path) -> str:
    """Assistant text, thinking and tool calls (not tool results, which hold file contents)."""
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("type") != "assistant":
            continue
        for block in msg.get("message", {}).get("content", []):
            if block.get("type") == "text":
                out.append("ASSISTANT: " + block["text"])
            elif block.get("type") == "thinking" and block.get("thinking"):
                out.append("THINKING: " + block["thinking"])
            elif block.get("type") == "tool_use":
                out.append(f"TOOL {block.get('name')}: " + json.dumps(block.get("input"))[:3000])
    text = "\n".join(out)
    return text if len(text) <= MAX_TRANSCRIPT else text[:MAX_TRANSCRIPT] + "\n[truncated]"


def main(task: str, cond: str, rep_: int = 1) -> None:
    spec = TASKS[task][0]
    out = WORK / f"{task}-{cond}.out"
    questions = (HERE / "quizzes" / f"{spec}.md").read_text(encoding="utf-8")
    debrief = out / "readback" / "DEBRIEF.md"
    doc_path = debrief if cond != "without" and debrief.exists() else out / "summary.md"
    doc = doc_path.read_text(encoding="utf-8")

    answers, c1 = ask(READER_MODEL, READER.format(doc=doc, questions=questions))
    grades, c2 = ask(GRADER_MODEL, GRADER.format(questions=questions, answers=json.dumps(answers, indent=1),
                                                 diff=(out / "diff.patch").read_text(encoding="utf-8")[:60_000],
                                                 transcript=condensed_transcript(out / "transcript.jsonl")))
    if cond != "without" and (out / "readback" / "decisions.jsonl").exists():
        recs = [json.loads(l) for l in (out / "readback" / "decisions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        decisions = {"count": len(recs), "live": sum(r.get("logged") == "live" for r in recs),
                     "decisions": [r["title"] for r in recs]}
        c3 = 0
    else:
        decisions, c3 = ask(GRADER_MODEL, COUNTER.format(text=doc))
    scores = [float(grades[str(i)]["score"]) for i in range(1, 9)]
    result = {"task": task, "cond": cond, "output": doc_path.name, "output_words": len(doc.split()),
              "score": sum(scores), "by_group": {"what": sum(scores[0:3]), "why": sum(scores[3:6]),
                                                 "verify_undo": sum(scores[6:8])},
              "answers": answers, "grades": grades, "decisions": decisions,
              "grading_cost_usd": round(c1 + c2 + c3, 4)}
    (out / f"grade-{rep_}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("task", "cond", "score", "by_group", "output_words", "grading_cost_usd")}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1)
