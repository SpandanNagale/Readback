"""Session folders and append-only JSONL files under <root>/.readback/."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from . import gitinfo
from .redact import redact_obj
from .events import V, now

DIR = ".readback"
EVENTS, DECISIONS, NOTES, META = "events.jsonl", "decisions.jsonl", "notes.jsonl", "session.json"
PLACEHOLDER = "<!-- agent:"  # report.py writes these into DEBRIEF.md for the agent to replace


def find_root(start) -> Path:
    """Nearest parent holding .git, else start itself."""
    p = Path(start).resolve()
    for d in (p, *p.parents):
        if (d / ".git").exists():
            return d
    return p


def new_session_id() -> str:
    import random
    import string

    tail = "".join(random.choices(string.ascii_lowercase + string.digits, k=3))
    return datetime.now().strftime("rb-%Y%m%d-%H%M-") + tail


def _write_json_line(path: Path, record: dict) -> None:
    # One write call per line, opened in append mode, so concurrent hooks don't interleave lines.
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _count_lines(path: Path) -> int:
    # ponytail: rereads the file per append; fine for thousands of events, keep a counter file if sessions grow huge.
    if not path.exists():
        return 0
    with open(path, "rb") as f:
        return sum(1 for _ in f)


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.base = self.root / DIR

    # --- sessions -------------------------------------------------------------

    def current(self) -> Optional[str]:
        p = self.base / "current"
        if p.exists():
            sid = p.read_text(encoding="utf-8").strip()
            if sid and (self.base / sid).is_dir():
                return sid
        return None

    def session_dir(self, sid: str) -> Path:
        return self.base / sid

    def meta(self, sid: str) -> dict:
        return json.loads((self.session_dir(sid) / META).read_text(encoding="utf-8"))

    def _write_meta(self, sid: str, meta: dict) -> None:
        clean, _ = redact_obj(meta)
        (self.session_dir(sid) / META).write_text(json.dumps(clean, indent=1, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")

    def create_session(self, agent: str = "claude-code", claude_session: Optional[str] = None) -> str:
        sid = new_session_id()
        while self.session_dir(sid).exists():
            sid = new_session_id()
        self.session_dir(sid).mkdir(parents=True)
        self._write_meta(sid, {
            "v": V, "session": sid, "started": now(), "agent": agent, "model": None,
            "base_commit": gitinfo.base_commit(self.root),
            "already_dirty": gitinfo.dirty_paths(self.root),
            "depth": "standard", "task": None, "claude_session": claude_session,
        })
        if self.ensure_gitignore():  # after the dirty snapshot, so our own edit isn't counted
            meta = self.meta(sid)
            meta["gitignore_added"] = True
            self._write_meta(sid, meta)
        (self.base / "current").write_text(sid + "\n", encoding="utf-8")
        _write_json_line(self.base / "index.jsonl", {"session": sid, "started": now(), "task": None})
        return sid

    def ensure_session(self, agent: str = "claude-code") -> str:
        """The current session, or a new one if there is none (hooks use this)."""
        return self.current() or self.create_session(agent)

    def start(self, task: str, depth: str = "standard", model: Optional[str] = None,
              agent: str = "claude-code") -> str:
        """Called by the skill at task start. Claims the session a SessionStart hook
        opened if nobody has claimed it yet; otherwise opens a new one."""
        sid = self.current()
        if sid is None or self.meta(sid).get("task") is not None:
            sid = self.create_session(agent)
        meta = self.meta(sid)
        meta.update(task=task, depth=depth, model=model or meta.get("model"), agent=agent)
        self._write_meta(sid, meta)
        _write_json_line(self.base / "index.jsonl", {"session": sid, "started": meta["started"],
                                                     "task": redact_obj(task)[0]})
        return sid

    def ensure_gitignore(self, entry: str = ".readback/") -> bool:
        """Add `entry` to .gitignore in a git repo. Returns True if it added the line."""
        if not (self.root / ".git").exists():
            return False
        gi = self.root / ".gitignore"
        text = gi.read_text(encoding="utf-8") if gi.exists() else ""
        if any(line.strip().strip("/") == entry.strip("/") for line in text.splitlines()):
            return False
        sep = "" if text == "" or text.endswith("\n") else "\n"
        with open(gi, "a", encoding="utf-8", newline="\n") as f:
            f.write(f"{sep}{entry}\n")
        return True

    # --- appends --------------------------------------------------------------

    def append_event(self, sid: str, record: dict) -> dict:
        path = self.session_dir(sid) / EVENTS
        clean, changed = redact_obj(record)
        clean["session"] = sid
        clean["seq"] = _count_lines(path) + 1
        clean["redacted"] = bool(clean.get("redacted")) or changed
        _write_json_line(path, clean)
        return clean

    def next_decision_id(self, sid: str) -> str:
        return f"D-{_count_lines(self.session_dir(sid) / DECISIONS) + 1:03d}"

    def append_decision(self, sid: str, record: dict) -> dict:
        clean, _ = redact_obj(record)
        clean["session"] = sid
        clean["id"] = self.next_decision_id(sid)
        _write_json_line(self.session_dir(sid) / DECISIONS, clean)
        return clean

    def append_note(self, sid: str, record: dict) -> dict:
        clean, _ = redact_obj(record)
        clean["session"] = sid
        _write_json_line(self.session_dir(sid) / NOTES, clean)
        return clean

    def read(self, sid: str, name: str) -> list:
        p = self.session_dir(sid) / name
        if not p.exists():
            return []
        return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
