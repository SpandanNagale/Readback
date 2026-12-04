"""`readback install --agent claude-code`.

Copies the skill to ~/.claude/skills/readback and merges the hooks into the repo's
.claude/settings.local.json (personal, gitignored). Existing settings and hooks are kept;
readback's hook is added once per event, so running install again changes nothing.
The old settings file is kept as settings.local.json.bak; --dry-run only reports.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

from . import gitinfo
from .store import Store

HOOK_EVENTS = ("SessionStart", "UserPromptSubmit", "PostToolUse", "PostToolUseFailure", "Stop", "SessionEnd")
TOOL_EVENTS = ("PostToolUse", "PostToolUseFailure")
LOCAL_SETTINGS = ".claude/settings.local.json"
# ponytail: the skill is read from the source checkout, so install needs a clone (pip install -e);
# ship it as package data if readback is ever published to PyPI.
SKILL_SRC = Path(__file__).resolve().parents[2] / "skill"


def hook_command() -> str:
    """This interpreter, by absolute path, so the hook works whatever `python` is on PATH."""
    exe = Path(sys.executable).as_posix()
    exe = f'"{exe}"' if " " in exe else exe
    return f"{exe} -m readback log --agent claude-code"


def _is_ours(hook) -> bool:
    return isinstance(hook, dict) and "readback log" in str(hook.get("command", ""))


def merge_hooks(settings: dict, command: str) -> list:
    """Add readback's hook to each event that lacks one. Returns the events changed.
    Raises ValueError, before changing anything, if `hooks` has a shape it does not expect."""
    hooks = settings.get("hooks", {})
    if not isinstance(hooks, dict) or not all(isinstance(hooks.get(e, []), list) for e in HOOK_EVENTS):
        raise ValueError("`hooks` is not shaped as {event: [matcher groups]}")
    added = []
    for ev in HOOK_EVENTS:
        groups = hooks.setdefault(ev, [])
        if any(_is_ours(h) for g in groups if isinstance(g, dict) for h in g.get("hooks") or []):
            continue
        group = {"hooks": [{"type": "command", "command": command}]}
        groups.append({"matcher": "*", **group} if ev in TOOL_EVENTS else group)
        added.append(ev)
    settings["hooks"] = hooks
    return added


def install_claude_code(root: Path, home: Path, dry_run: bool = False) -> list:
    """Returns one line per thing done, for the user."""
    if not (SKILL_SRC / "SKILL.md").exists():
        raise SystemExit(f"readback: skill folder not found at {SKILL_SRC}; install from a clone with "
                         "`python -m pip install -e .`")
    path = root / LOCAL_SETTINGS
    settings = {}
    if path.exists():
        try:
            settings = json.loads(path.read_text(encoding="utf-8-sig") or "{}")
        except json.JSONDecodeError as e:
            raise SystemExit(f"readback: {path} is not valid JSON ({e}); fix it and run install again. "
                             "Nothing was changed.")
        if not isinstance(settings, dict):
            raise SystemExit(f"readback: {path} is not a JSON object. Nothing was changed.")
    try:
        added = merge_hooks(settings, hook_command())
    except ValueError as e:
        raise SystemExit(f"readback: {path}: {e}. Nothing was changed.")

    done = []
    would = "would " if dry_run else ""
    dst = home / ".claude" / "skills" / "readback"
    if not dry_run:
        shutil.copytree(SKILL_SRC, dst, dirs_exist_ok=True)
    done.append(f"skill: {would}copy to {dst.as_posix()}")

    if added:
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                shutil.copy2(path, path.with_name(path.name + ".bak"))
                done.append(f"backup: {LOCAL_SETTINGS}.bak")
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
            os.replace(tmp, path)  # atomic: a crash never leaves half a settings file
        done.append(f"hooks: {would}add {', '.join(added)} to {LOCAL_SETTINGS}")
    else:
        done.append(f"hooks: already in {LOCAL_SETTINGS}")

    store = Store(root)
    for entry in (".readback/", LOCAL_SETTINGS):
        # check-ignore also honours global and nested ignore files; exits non-zero when not ignored
        probe = entry + "x" if entry.endswith("/") else entry
        if (root / ".git").exists() and gitinfo._git(root, "check-ignore", "-q", probe) is None:
            if dry_run:
                done.append(f".gitignore: would add {entry}")
            elif store.ensure_gitignore(entry):
                done.append(f".gitignore: added {entry}")
    return done
