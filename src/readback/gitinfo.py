"""Facts from git: base commit, files dirty before the session, files changed since."""
from __future__ import annotations

from pathlib import Path
from typing import Optional


def _git(root: Path, *args: str) -> Optional[str]:
    import subprocess  # lazy: hooks import this module on every tool call

    try:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def base_commit(root: Path) -> Optional[str]:
    out = _git(root, "rev-parse", "HEAD")
    return out.strip() if out else None


def dirty_paths(root: Path) -> list:
    """Paths already modified or untracked, excluding .readback/ itself."""
    out = _git(root, "status", "--porcelain") or ""
    paths = [line[3:].strip().strip('"') for line in out.splitlines() if len(line) > 3]
    return [p for p in paths if not p.startswith(".readback")]


def _count_file_lines(path: Path):
    """Line count of a new file, or None if it looks binary. Content is read, never stored."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data[:8192]:
        return None
    return data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)


def changed_files(root: Path, base: Optional[str]) -> Optional[list]:
    """Every file changed since `base` (commits made during the session plus the working
    tree), as dicts {path, status A|M|D, added, removed}; added/removed are None for binary
    files. Untracked files count as added. Returns None when git can't answer (no repo or base)."""
    if not base:
        return None
    status = _git(root, "-c", "core.quotepath=off", "diff", "--no-renames", "--name-status", base)
    nums = _git(root, "-c", "core.quotepath=off", "diff", "--no-renames", "--numstat", base)
    untracked = _git(root, "-c", "core.quotepath=off", "ls-files", "--others", "--exclude-standard")
    if status is None or nums is None or untracked is None:
        return None
    counts = {}
    for line in nums.splitlines():
        a, r, path = line.split("\t", 2)
        counts[path] = (None if a == "-" else int(a), None if r == "-" else int(r))
    out = []
    for line in status.splitlines():
        st, path = line.split("\t", 1)
        a, r = counts.get(path, (None, None))
        out.append({"path": path, "status": st[0], "added": a, "removed": r})
    for path in untracked.splitlines():
        out.append({"path": path, "status": "A", "added": _count_file_lines(root / path), "removed": 0})
    return [f for f in out if not f["path"].startswith(".readback")]
