"""Claude Code hook payload (JSON on stdin) -> readback event dict.

Field names checked against payloads recorded from Claude Code 2.1.332;
see tests/fixtures/claude_code/.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from ..events import event

MAX_DETAIL = 2048
EDIT_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}
SUBAGENT_TOOLS = {"Task", "Agent"}
# A test runner at the start of one step of a compound command, after optional env vars and a
# launcher (any `<exe> -m`, npx, uv run...). Anchoring keeps `python -c "...pytest..."` from counting.
TEST_CMD = re.compile(
    r"^(?:\w+=\S*\s+)*(?:(?:\"[^\"]+\"|'[^']+'|\S+)\s+-m\s+|npx\s+|uv\s+run\s+|poetry\s+run\s+|pipenv\s+run\s+)?"
    r"(?:\S*/)?(pytest|py\.test|unittest|(?:npm|yarn|pnpm|bun)\s+(?:run\s+)?test|go\s+test|cargo\s+test"
    r"|mvn\s+test|\S*gradle\w*\s+test|jest|vitest|rspec|phpunit|dotnet\s+test|tox|nox)\b")
STEPS = re.compile(r"&&|\|\||;|\||\n")


def is_test(cmd: str) -> bool:
    return any(TEST_CMD.match(step.strip()) for step in STEPS.split(cmd or ""))
EXIT_CODE = re.compile(r"Exit code (-?\d+)")


def _truncate(s: Optional[str]) -> Optional[str]:
    if s is None:
        return None
    return s if len(s) <= MAX_DETAIL else s[:MAX_DETAIL] + "…[truncated]"


def _rel(path: Optional[str], root: Path) -> Optional[str]:
    if not path:
        return None
    try:
        return Path(path).resolve().relative_to(root.resolve()).as_posix()
    except (ValueError, OSError):
        return path


def _line_counts(tool_input: dict, resp: dict) -> tuple:
    """(added, removed) from the structured patch; for a new file, its line count."""
    patch = resp.get("structuredPatch") if isinstance(resp, dict) else None
    if patch:
        lines = [ln for hunk in patch for ln in hunk.get("lines", [])]
        return sum(ln.startswith("+") for ln in lines), sum(ln.startswith("-") for ln in lines)
    content = tool_input.get("content")
    if isinstance(content, str):
        return content.count("\n") + (0 if content.endswith("\n") or not content else 1), 0
    return None, None


def to_event(payload: dict, root: Path) -> Optional[dict]:
    """Convert one hook payload. Returns None for payloads readback does not record."""
    name = payload.get("hook_event_name")
    if name == "SessionStart":
        return event("session_start", detail=payload.get("source"))
    if name == "UserPromptSubmit":
        return event("prompt", detail=_truncate(payload.get("prompt")))
    if name == "SessionEnd":
        return event("session_end", detail=payload.get("reason"))
    if name not in ("PostToolUse", "PostToolUseFailure"):
        return None

    tool = payload.get("tool_name") or ""
    ti = payload.get("tool_input") or {}
    resp = payload.get("tool_response") or {}
    failed = name == "PostToolUseFailure"
    common = dict(tool=tool, duration_ms=payload.get("duration_ms"))

    if tool in SHELL_TOOLS:
        cmd = ti.get("command", "")
        exit_code = 0
        if failed:
            m = EXIT_CODE.search(payload.get("error") or "")
            exit_code = int(m.group(1)) if m else None
        etype = "test_run" if is_test(cmd) else "shell"
        if failed and exit_code is None:
            etype = "error"
        return event(etype, detail=_truncate(cmd), exit_code=exit_code, **common)

    path = _rel(ti.get("file_path") or ti.get("notebook_path"), root)
    if failed:
        return event("error", path=path, detail=_truncate(payload.get("error")), **common)
    if tool in EDIT_TOOLS:
        added, removed = _line_counts(ti, resp)
        etype = "file_create" if isinstance(resp, dict) and resp.get("type") == "create" else "file_edit"
        return event(etype, path=path, lines_added=added, lines_removed=removed, **common)
    if tool == "Read":
        return event("file_read", path=path, **common)
    if tool in SUBAGENT_TOOLS:
        return event("subagent", detail=_truncate(ti.get("description")), **common)
    return None  # Glob, Grep, web tools and the like: no matching event type
