"""Event records for events.jsonl (version 1). Kept free of heavy imports: hooks load it on every tool call."""
from datetime import datetime

V = 1
EVENT_TYPES = (
    "session_start", "prompt", "file_read", "file_edit", "file_create",
    "file_delete", "shell", "test_run", "error", "subagent", "session_end",
)


def now() -> str:
    """Local time with UTC offset, to the second: 2026-12-03T19:45:12+05:30."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def event(type: str, *, tool=None, path=None, lines_added=None, lines_removed=None,
          exit_code=None, duration_ms=None, detail=None, agent="claude-code") -> dict:
    """One event. `detail` holds a command, prompt or error text (redacted, max 2 KB);
    `session`, `seq` and `redacted` are filled in by the store on append."""
    if type not in EVENT_TYPES:
        raise ValueError(f"unknown event type: {type}")
    return {"v": V, "ts": now(), "session": "", "seq": 0, "agent": agent, "type": type,
            "tool": tool, "path": path, "lines_added": lines_added, "lines_removed": lines_removed,
            "exit_code": exit_code, "duration_ms": duration_ms, "detail": detail, "redacted": False}
