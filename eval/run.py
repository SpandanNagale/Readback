"""Run one eval task in one condition: python eval/run.py T1 with|without

Clones the task's repo at its commit into WORK/<task>-<cond>, installs readback there for
the `with` condition (the `without` condition disables the Skill tool and has no hooks),
runs headless Claude Code on the task prompt, and saves the raw outputs to
WORK/<task>-<cond>.out/. Raw outputs hold the repo's code and local paths: they stay
outside this repo. Paths below are for the author's machine; set EVAL_WORK and
EVAL_REPOS to rerun elsewhere.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPOS = Path(os.environ.get("EVAL_REPOS", HERE.parents[1]))
WORK = Path(os.environ.get("EVAL_WORK", Path(os.environ.get("TEMP", "/tmp")) / "readback-eval"))
MODEL = "claude-opus-5-5"
PT_PY = WORK / "venv-pt" / "Scripts" / "python.exe"  # Flask stack + pytest + PyPDF2 + pypdf

TASKS = {
    "T1": ("T1-bugfix", "Personal Tracker", "6bf3090", PT_PY, None),
    "T2": ("T2-feature", "Plumb", "b84031f", REPOS / "Plumb" / ".venv" / "Scripts" / "python.exe", "src"),
    "T3": ("T3-refactor", "Keel", "abec997", Path(sys.executable), None),
    "T4": ("T4-new-module", "Plumb", "b84031f", REPOS / "Plumb" / ".venv" / "Scripts" / "python.exe", "src"),
    "T5": ("T5-dependency", "Personal Tracker", "6bf3090", PT_PY, None),
}


def prompt_for(spec: str, py: Path) -> str:
    text = (HERE / "tasks" / f"{spec}.md").read_text(encoding="utf-8")
    quote = re.search(r"^> (.+)$", text, re.M).group(1)
    exe = py.as_posix()
    return quote.replace("{PY}", f'"{exe}"' if " " in exe else exe)


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True).stdout


def main(task: str, cond: str) -> None:
    spec, repo, commit, py, pythonpath = TASKS[task]
    work, out = WORK / f"{task}-{cond}", WORK / f"{task}-{cond}.out"
    t0 = time.time()
    rc = run_agent(task, cond, spec, repo, commit, py, pythonpath, work, out)
    collect(task, cond, repo, commit, work, out, rc, round(time.time() - t0))


def run_agent(task, cond, spec, repo, commit, py, pythonpath, work: Path, out: Path) -> int:
    for p in (work, out):
        if p.exists():
            shutil.rmtree(p, onerror=lambda f, path, _: (os.chmod(path, 0o700), f(path)))
    out.mkdir(parents=True)
    git(WORK, "clone", "-q", str(REPOS / repo), str(work))
    git(work, "checkout", "-q", commit)
    if cond == "with":
        subprocess.run([sys.executable, "-m", "readback", "install", "--agent", "claude-code"], cwd=work, check=True)

    env = dict(os.environ)
    if pythonpath:  # the repo's venv has an editable install of the original; test the clone instead
        env["PYTHONPATH"] = str(work / pythonpath)
    prompt = prompt_for(spec, py)
    tools = "Bash Read Edit Write Glob Grep" + (" Skill" if cond == "with" else "")
    cmd = [shutil.which("claude"), "-p", prompt, "--model", MODEL, "--permission-mode", "acceptEdits",
           "--allowedTools", tools, "--output-format", "stream-json", "--verbose"]
    if cond == "without":
        cmd += ["--disallowedTools", "Skill"]
    with open(out / "transcript.jsonl", "w", encoding="utf-8") as f:
        return subprocess.run(cmd, cwd=work, env=env, stdout=f, stderr=subprocess.STDOUT).returncode


def collect(task, cond, repo, commit, work: Path, out: Path, rc, wall) -> None:
    result = {}
    for line in (out / "transcript.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("type") == "result":
            result = msg
    git(work, "add", "-A", "-N")  # untracked files show in the diff; ignored ones (.readback) stay out
    excl = ["--", ".", ":!.readback", ":!.claude", ":!.gitignore"]
    (out / "diff.patch").write_text(git(work, "diff", commit, *excl), encoding="utf-8")
    (out / "numstat.txt").write_text(git(work, "diff", "--numstat", commit, *excl), encoding="utf-8")
    (out / "summary.md").write_text(result.get("result") or "", encoding="utf-8")
    sessions = sorted((work / ".readback").glob("rb-*")) if (work / ".readback").is_dir() else []
    if (out / "readback").exists():
        shutil.rmtree(out / "readback")
    if sessions:
        shutil.copytree(sessions[-1], out / "readback")
    usage = result.get("usage") or {}
    meta = {"task": task, "cond": cond, "repo": repo, "commit": commit, "model": MODEL, "exit": rc,
            "wall_s": wall, "cost_usd": result.get("total_cost_usd"), "turns": result.get("num_turns"),
            "usage": usage, "readback_sessions": len(sessions)}
    (out / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("task", "cond", "exit", "wall_s", "cost_usd", "turns")}))


if __name__ == "__main__":
    if sys.argv[3:] == ["collect"]:  # redo the outputs of a finished run without rerunning the agent
        t, c = sys.argv[1], sys.argv[2]
        _, repo_, commit_, *_ = TASKS[t]
        collect(t, c, repo_, commit_, WORK / f"{t}-{c}", WORK / f"{t}-{c}.out", None, None)
    else:
        main(sys.argv[1], sys.argv[2])
