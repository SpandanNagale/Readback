"""Facts from git. Phase 3 adds diff stats and changed files here."""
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
