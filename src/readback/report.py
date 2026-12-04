"""Builds the factual parts of a session report: timeline.md and the DEBRIEF.md scaffold.

Everything here comes from session.json, the JSONL logs and git. The prose (TL;DR, what
and why per file, estimates, walkthroughs, risks) is left as `<!-- agent: ... -->`
placeholders for the agent to fill, so a reader can tell facts from explanations.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

import re

from . import gitinfo
from .adapters.claude_code import STEPS, TEST_CMD
from .events import now
from .redact import redact
from .store import DECISIONS, EVENTS, NOTES, PLACEHOLDER, Store

SECTIONS = {"quick": (1, 2, 3, 8, 10), "standard": tuple(range(1, 13)), "deep": tuple(range(1, 15))}
TITLES = {1: "TL;DR", 2: "Session facts", 3: "Change map", 4: "Flow diagram", 5: "Key function walkthroughs",
          6: "Decision records", 7: "Assumptions", 8: "Not done and known gaps", 9: "Risks",
          10: "How to verify", 11: "How to undo", 12: "Reading order", 13: "Glossary",
          14: "Check your understanding"}


def agent(hint: str) -> str:
    return f"{PLACEHOLDER} {hint} -->"


def _one_line(s, n: int = 100) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def _cell(s) -> str:
    return _one_line(s, 300).replace("|", "\\|")


def _command(cmd: Optional[str], test: bool = False) -> str:
    """The part of a compound shell command worth showing: the test step for a test run,
    otherwise the command without a leading `cd <dir> &&`."""
    cmd = cmd or ""
    if test:
        hit = [p.strip() for p in STEPS.split(cmd) if TEST_CMD.match(p.strip())]
        if hit:
            return hit[-1]
    return re.sub(r"^cd\s+(\"[^\"]*\"|'[^']*'|\S+)\s*&&\s*", "", cmd)


def _norm(p: str) -> str:
    return p.replace("\\", "/").removeprefix("./") if p else p


def _minutes(start: str, end: str) -> Optional[int]:
    try:
        return round((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() / 60)
    except (TypeError, ValueError):
        return None


class Session:
    """Everything the report needs, loaded once."""

    def __init__(self, store: Store, sid: str):
        self.store, self.sid = store, sid
        self.meta = store.meta(sid)
        self.events = store.read(sid, EVENTS)
        self.decisions = store.read(sid, DECISIONS)
        self.notes = store.read(sid, NOTES)
        self.dirty = set(self.meta.get("already_dirty") or [])
        git = gitinfo.changed_files(store.root, self.meta.get("base_commit"))
        self.from_git = git is not None
        self.files = [f for f in (git if git is not None else self._files_from_events())
                      if f["path"] not in self.dirty and not self._only_our_gitignore_line(f)]

    def _only_our_gitignore_line(self, f: dict) -> bool:
        return (f["path"] == ".gitignore" and bool(self.meta.get("gitignore_added"))
                and (f["added"], f["removed"]) == (1, 0))

    def _files_from_events(self) -> list:
        files = {}
        for e in self.events:
            if e["type"] in ("file_edit", "file_create", "file_delete") and e.get("path"):
                f = files.setdefault(e["path"], {"path": e["path"], "status": "M", "added": 0, "removed": 0})
                if e["type"] == "file_create":
                    f["status"] = "A"
                if e["type"] == "file_delete":
                    f["status"] = "D"
                f["added"] += e.get("lines_added") or 0
                f["removed"] += e.get("lines_removed") or 0
        return list(files.values())

    def decisions_for(self, path: str) -> list:
        return [d["id"] for d in self.decisions if path in {_norm(f) for f in d.get("files") or []}]

    def tests(self) -> list:
        """(command, last exit code, times run) per distinct test command, in first-run order."""
        seen = {}
        for e in self.events:
            if e["type"] == "test_run":
                cmd = _command(e.get("detail"), test=True)
                _, _, n = seen.get(cmd, (None, None, 0))
                seen[cmd] = (cmd, e.get("exit_code"), n + 1)
        return list(seen.values())

    def superseded_by(self) -> dict:
        return {d["supersedes"]: d["id"] for d in self.decisions if d.get("supersedes")}


# --- timeline.md -------------------------------------------------------------------

def _event_line(e: dict) -> str:
    t, path, detail = e["type"], e.get("path"), e.get("detail")
    lines = f" +{e.get('lines_added') or 0} −{e.get('lines_removed') or 0}" if t in ("file_edit", "file_create") else ""
    if t in ("shell", "test_run"):
        label = "test" if t == "test_run" else "shell"
        return f"{label} `{_one_line(_command(detail, t == 'test_run'), 120)}` → exit {e.get('exit_code')}"
    if t == "prompt":
        return f"prompt: “{_one_line(detail, 160)}”"
    if t == "error":
        return f"**error** in {e.get('tool') or '?'}{f' `{path}`' if path else ''}: {_one_line(detail, 120)}"
    if path:
        return f"{t.replace('file_', '')} `{path}`{lines}"
    return t.replace("_", " ") + (f" ({_one_line(detail, 60)})" if detail else "")


def timeline(s: Session) -> str:
    rows = [(e["ts"], 0, i, _event_line(e)) for i, e in enumerate(s.events)]
    rows += [(d["ts"], 1, i, f"**{d['id']}** decided: {_one_line(d['title'], 80)} → {d['choice']} ({d['logged']})")
             for i, d in enumerate(s.decisions)]
    rows += [(n["ts"], 2, i, f"note [{n['tag']}]: {_one_line(n['text'], 120)}") for i, n in enumerate(s.notes)]
    rows.sort()
    m = s.meta
    out = [f"# Timeline: {_one_line(m.get('task') or 'untitled session', 120)}", "",
           f"`{s.sid}` · {m.get('agent')} · started {m.get('started')}", "",
           "| Time | What |", "| ---- | ---- |"]
    day = None
    for ts, _, _, text in rows:
        if ts[:10] != day:
            day = ts[:10]
            out.append(f"| **{day}** | |")
        out.append(f"| {ts[11:19]} | {text.replace('|', chr(92) + '|')} |")
    return "\n".join(out) + "\n"


# --- DEBRIEF.md sections -------------------------------------------------------------

def _facts(s: Session, ended: str) -> list:
    m = s.meta
    files = s.files
    counts = {k: sum(f["status"] == k for f in files) for k in "MAD"}
    added = sum(f["added"] or 0 for f in files)
    removed = sum(f["removed"] or 0 for f in files)
    binary = sum(f["added"] is None for f in files)
    mins = _minutes(m.get("started"), ended)
    tests = s.tests()
    live = sum(d["logged"] == "live" for d in s.decisions)
    edited = {e.get("path") for e in s.events if e["type"] in ("file_edit", "file_create")}
    dirty = [f"`{p}`" + (" (also edited this session; its diff mixes both)" if p in edited else "")
             for p in sorted(s.dirty)]
    by_type = lambda *ts: sum(e["type"] in ts for e in s.events)  # noqa: E731
    rows = [
        ("Agent / model", f"{m.get('agent')} / {m.get('model') or 'unknown'}"),
        ("Started / report built", f"{m.get('started')} / {ended}" + (f" ({mins} min)" if mins is not None else "")),
        ("Base commit", f"`{m['base_commit'][:12]}`" if m.get("base_commit") else "none (not a git repo or no commits)"),
        ("Files touched", f"{len(files)}: {counts['M']} changed, {counts['A']} added, {counts['D']} deleted"
                          + ("" if s.from_git else " (from hook events; git unavailable)")),
        ("Lines", f"+{added} / −{removed}" + (f" ({binary} binary file(s) not counted)" if binary else "")),
        ("Tests run", "; ".join(f"`{_one_line(c, 80)}`: exit {x}" + (f" (×{n})" if n > 1 else "")
                                for c, x, n in tests) or "no tests run"),
        ("Decisions", f"{live} live, {len(s.decisions) - live} reconstructed"),
        ("Hook events", f"{by_type('prompt')} prompts, {by_type('file_read')} reads, "
                        f"{by_type('file_edit', 'file_create')} edits, {by_type('shell', 'test_run')} commands, "
                        f"{by_type('error')} errors" if s.events else "none (hooks not installed)"),
        ("Excluded (already modified before session)", ", ".join(dirty) or "none"),
    ]
    return ["| Fact | Value |", "| ---- | ----- |"] + [f"| {k} | {_cell(v)} |" for k, v in rows]


def _change_map(s: Session) -> list:
    if not s.files:
        return ["No files changed."]
    out = ["| File | Status | Lines | What changed | Why | Decisions |",
           "| ---- | ------ | ----- | ------------ | --- | --------- |"]
    for f in sorted(s.files, key=lambda f: f["path"]):
        lines = "binary" if f["added"] is None else f"+{f['added']} −{f['removed']}"
        what = agent("what changed")
        if f["path"] == ".gitignore" and s.meta.get("gitignore_added"):
            what = "includes the `.readback/` line readback added; " + what  # agent edited it too
        ids = ", ".join(s.decisions_for(f["path"])) or "none logged"
        out.append(f"| `{f['path']}` | {f['status']} | {lines} | {what} | {agent('why, citing D-###')} | {ids} |")
    return out


def _decision_records(s: Session) -> list:
    if not s.decisions:
        return ["No decisions were logged. " + agent("if any choice was made, log it with "
                                                     "`readback decide --reconstructed` and rebuild")]
    later = s.superseded_by()
    out = []
    for d in s.decisions:
        out += [f"### {d['id']} · {_one_line(d['title'], 120)} ({d['logged']})", ""]
        if d.get("supersedes"):
            out.append(f"- **Supersedes:** {d['supersedes']}")
        if d["id"] in later:
            out.append(f"- **Superseded by:** {later[d['id']]}")
        out += [f"- **Context:** {d['context']}", "- **Options considered:**"]
        out += [f"  - {o['name']}: {o['tradeoff']}" for o in d["options"]]
        out += [f"- **Choice:** {d['choice']}", f"- **Reason:** {d['reason']}",
                f"- **Confidence / reversible:** {d['confidence']} / {d['reversible']}"]
        if d.get("files"):
            out.append("- **Files:** " + ", ".join(f"`{_norm(f)}`" for f in d["files"]))
        out.append("- **With each alternative:**")
        out += [f"  - {o['name']}: Estimate: {agent('speed, complexity, dependencies, what breaks or gets easier')}"
                for o in d["options"] if o["name"] != d["choice"]]
        out.append("")
    return out[:-1]


def _note_lines(s: Session, *tags: str) -> list:
    return [f"- [{n['tag']}] {n['text']}" + (" · " + ", ".join(f"`{f}`" for f in n["files"]) if n.get("files") else "")
            for n in s.notes if n["tag"] in tags]


def _undo(s: Session) -> list:
    base = s.meta.get("base_commit")
    if not base:
        return ["No base commit, so git cannot undo this session. " + agent("list how to undo each change by hand")]
    tracked = [f["path"] for f in s.files if f["status"] in "MD"]
    new = [f["path"] for f in s.files if f["status"] == "A"]
    cmds = []
    if tracked:
        cmds.append(f"git checkout {base[:12]} -- " + " ".join(tracked))
    if new:
        cmds.append("rm " + " ".join(new) + "   # files added this session")
    out = ["```bash"] + (cmds or ["# nothing to undo in git"]) + ["```", ""]
    head = gitinfo.base_commit(s.store.root)
    if head and head != base:
        out += [f"Commits were made during the session; list them with `git log --oneline {base[:12]}..HEAD`.", ""]
    return out + ["Side effects to reverse: " + agent("migrations, config, installs, data; or None.")]


def debrief(s: Session, depth: str, ended: str) -> str:
    m = s.meta
    tests = s.tests()
    failing = [f"- test `{_one_line(c, 100)}` last exited {x}" for c, x, _ in tests if x not in (0, None)]
    walk = ("every changed function" if depth == "deep" else "the 3 to 7 most important functions")
    body = {
        1: ["- **Built:** " + agent("one or two lines"),
            "- **Status:** " + agent("done | partly done | blocked: one clause"),
            "- **Check first:** " + agent("the one thing to check")],
        2: _facts(s, ended),
        3: _change_map(s),
        4: [agent("Mermaid flowchart of how data and calls move through the new or changed code; mark new nodes")],
        5: [agent(f"walkthroughs of {walk}, per references/walkthrough-guide.md; excerpts copied from disk")],
        6: _decision_records(s),
        7: _note_lines(s, "assumption") + [agent("anything else you guessed instead of asking, with where it lives; "
                                                 "or None.")],
        8: _note_lines(s, "deferred", "question") + failing
           + [agent("unfinished work, TODOs added, skipped tests, stale docs not fixed (path:line); or None.")],
        9: (["| Risk | Where | Why it matters | Mitigation |", "| ---- | ----- | -------------- | ---------- |"]
            + [f"| {_cell(n['text'])} | {', '.join(n.get('files') or []) or '?'} | {agent('how likely, how bad')} "
               f"| {agent('mitigation')} |" for n in s.notes if n["tag"] == "risk"]
            + ["", agent("security, performance, fragile code, new dependencies not noted above; or None.")]),
        10: (["Commands run this session:", ""] + [f"- `{_one_line(c, 200)}` → exit {x}" for c, x, _ in tests]
             if tests else ["No tests were run this session."])
            + ["", agent("exact commands to run and what correct output looks like")],
        11: _undo(s),
        12: [agent("which files to read first and why")],
        13: [agent("new terms, libraries or patterns, one line each; or None.")],
        14: [agent("3 to 5 questions, answers in a <details> block citing D-### or paths")],
    }
    out = [f"# Debrief: {_one_line(m.get('task') or 'untitled session', 120)}", "",
           f"`{s.sid}` · depth: {depth} · {ended[:10]}", "",
           "<!-- Built by `readback report`. Facts and logged decisions are filled in; replace every "
           "`agent:` placeholder. Any sentence that says why cites a D-###; consequences of rejected "
           "options start with Estimate:. -->"]
    for n in SECTIONS[depth]:
        out += ["", f"## {n}. {TITLES[n]}", ""] + body[n]
    return "\n".join(out) + "\n"


def build(store: Store, sid: str, depth: Optional[str] = None, force: bool = False) -> tuple:
    """Write timeline.md (always) and DEBRIEF.md (unless one exists and not force).
    Returns (timeline path, debrief path, whether DEBRIEF.md was written)."""
    s = Session(store, sid)
    depth = depth or s.meta.get("depth") or "standard"
    d = store.session_dir(sid)
    ended = now()
    tl, db = d / "timeline.md", d / "DEBRIEF.md"
    _write(tl, timeline(s))
    wrote = force or not db.exists()
    if wrote:
        _write(db, debrief(s, depth, ended))
    return tl, db, wrote


def _write(path: Path, text: str) -> None:
    path.write_text(redact(text)[0], encoding="utf-8", newline="\n")
