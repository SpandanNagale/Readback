"""Collect every graded run into eval/runs/ and print the metrics tables: python eval/summarize.py

Copies only what a reader of the results needs (the agent's final reply, DEBRIEF.md, the
decision and note logs, line counts, grades and run metadata) with local paths replaced.
Diffs and transcripts hold the evaluated repos' code and stay out of this repo.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from statistics import mean

from run import HERE, TASKS, WORK

RUNS = HERE / "runs"
CONDS = ("without", "with", "with-v0")
COPY = ("summary.md", "numstat.txt", "readback/DEBRIEF.md", "readback/decisions.jsonl",
        "readback/notes.jsonl", "readback/timeline.md", "readback/session.json")


def scrub(text: str) -> str:
    """Replace machine-specific paths with placeholders."""
    for path, name in ((WORK.as_posix(), "<eval-work>"), (str(WORK), "<eval-work>"),
                       (Path.home().as_posix(), "<home>"), (str(Path.home()), "<home>"),
                       (Path.home().as_posix().replace("/", "\\\\"), "<home>")):
        text = text.replace(path, name)
    text = re.sub(r"C:[/\\]+Program Files[/\\]+Python\d+[/\\]+python\.exe", "<python>", text)
    return text.replace(os.environ.get("USERNAME", "\0"), "<user>")


def tokens(usage: dict) -> int:
    return sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                           "cache_read_input_tokens", "output_tokens"))


def event_completeness(out: Path):
    """Files with a hook edit event / files changed in git. None without hooks."""
    ev = out / "readback" / "events.jsonl"
    if not ev.exists():
        return None
    git_files = {l.split("\t")[2] for l in (out / "numstat.txt").read_text(encoding="utf-8").splitlines() if l}
    edited = {json.loads(l).get("path") for l in ev.read_text(encoding="utf-8").splitlines()
              if json.loads(l)["type"] in ("file_edit", "file_create")}
    return len(git_files & edited), len(git_files)


def run_row(task: str, cond: str) -> dict | None:
    out = WORK / f"{task}-{cond}.out"
    grades = sorted(out.glob("grade-*.json"))
    if not out.exists() or not grades:
        return None
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    g = [json.loads(p.read_text(encoding="utf-8")) for p in grades]
    dest = RUNS / task / cond
    if dest.exists():
        shutil.rmtree(dest)
    for name in COPY + tuple(p.name for p in grades) + ("meta.json",):
        src = out / name
        if src.exists():
            (dest / Path(name).name).parent.mkdir(parents=True, exist_ok=True)
            (dest / Path(name).name).write_text(scrub(src.read_text(encoding="utf-8")), encoding="utf-8")
    scores = [x["score"] for x in g]
    d = g[0]["decisions"]
    return {"task": task, "cond": cond, "score": mean(scores), "score_min": min(scores),
            "score_max": max(scores), "n": len(g),
            "what": mean(x["by_group"]["what"] for x in g), "why": mean(x["by_group"]["why"] for x in g),
            "verify_undo": mean(x["by_group"]["verify_undo"] for x in g),
            "decisions": d.get("count"), "live": d.get("live"), "words": g[0]["output_words"],
            "tokens": tokens(meta.get("usage") or {}), "cost": meta.get("cost_usd"),
            "turns": meta.get("turns"), "wall_s": meta.get("wall_s"),
            "events": event_completeness(out),
            "grading_cost": sum(x.get("grading_cost_usd") or 0 for x in g)}


def main() -> None:
    rows = [r for t in TASKS for c in CONDS if (r := run_row(t, c))]
    (RUNS / "metrics.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("| Task | Condition | Score /8 (mean, range, n) | What /3 | Why /3 | Verify+undo /2 | Decisions (live) "
          "| Output words | Tokens | Cost | Events (edits seen / files changed) |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for r in rows:
        ev = f"{r['events'][0]}/{r['events'][1]}" if r["events"] else "n/a"
        dec = f"{r['decisions']} ({r['live']})" if r["live"] is not None else f"{r['decisions']} (in reply)"
        print(f"| {r['task']} | {r['cond']} | {r['score']:.2f} ({r['score_min']}–{r['score_max']}, {r['n']}) "
              f"| {r['what']:.2f} | {r['why']:.2f} | {r['verify_undo']:.2f} | {dec} | {r['words']} "
              f"| {r['tokens']:,} | ${r['cost']:.2f} | {ev} |")
    total = sum(r["cost"] or 0 for r in rows) + sum(r["grading_cost"] for r in rows)
    print(f"\nTotal spend recorded: ${total:.2f}")


if __name__ == "__main__":
    main()
