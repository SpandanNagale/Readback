"""readback command line: install, start, log, decide, note, report."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import __version__
from .redact import redact
from .events import now
from .store import EVENTS, PLACEHOLDER, Store, find_root

ADAPTERS = ("claude-code",)
STOP_REMINDER = (
    "readback: files changed in this session but its DEBRIEF.md is not written yet. "
    "If the task is done, write it now as the readback skill describes; "
    "if not, or no debrief is wanted, say so in one line and stop.")
# SessionStart stdout becomes context in Claude Code; this is the only text readback adds up front.
START_NUDGE = ("readback is on in this repo: before your first edit on any code-changing task, "
               "load the readback skill (with no argument) and log each design decision live with `readback decide`.")


def _store(args) -> Store:
    return Store(find_root(getattr(args, "root", None) or Path.cwd()))


def _session(store: Store) -> str:
    sid = store.current()
    if sid is None:
        raise SystemExit("readback: no session. Run `readback start --task \"...\"` first.")
    return sid


def cmd_start(args) -> int:
    store = _store(args)
    sid = store.start(task=args.task, depth=args.depth, model=args.model, agent=args.agent)
    print(store.session_dir(sid).as_posix())
    if store.meta(sid).get("gitignore_added"):
        print("added .readback/ to .gitignore", file=sys.stderr)
    return 0


def _split_option(text: str) -> dict:
    name, sep, tradeoff = text.partition(": ")
    if not sep or not name.strip() or not tradeoff.strip():
        raise SystemExit(f"readback: option must look like 'Name: trade-off', got {text!r}")
    return {"name": name.strip(), "tradeoff": tradeoff.strip()}


def cmd_decide(args) -> int:
    store = _store(args)
    sid = _session(store)
    from .schema import Decision

    options = [_split_option(o) for o in args.option]
    choice = args.choice.strip()
    for raw, o in zip(args.option, options):  # accept the full "Name: trade-off" text as the choice
        if choice == raw.strip():
            choice = o["name"]
    try:
        d = Decision(
            title=args.title, context=args.context, options=options, choice=choice, reason=args.reason, confidence=args.confidence,
            reversible=args.reversible, files=args.file or [],
            logged="reconstructed" if args.reconstructed else "live",
            supersedes=args.supersedes)
    except ValueError as e:
        raise SystemExit(f"readback: {e}")
    rec = store.append_decision(sid, d.to_dict())
    print(rec["id"])
    return 0


def cmd_note(args) -> int:
    store = _store(args)
    sid = _session(store)
    from .schema import Note

    try:
        n = Note(tag=args.tag, text=args.text, files=args.file or [])
    except ValueError as e:
        raise SystemExit(f"readback: {e}")
    store.append_note(sid, n.to_dict())
    return 0


def cmd_report(args) -> int:
    store = _store(args)
    sid = args.session or _session(store)
    if not store.session_dir(sid).is_dir():
        raise SystemExit(f"readback: no session {sid}")
    from .report import build

    tl, db, wrote = build(store, sid, depth=args.depth, force=args.force)
    print(tl.as_posix())
    print(db.as_posix())
    if wrote:
        n = db.read_text(encoding="utf-8").count(PLACEHOLDER)
        print(f"{n} placeholders to fill in DEBRIEF.md", file=sys.stderr)
    else:
        print("DEBRIEF.md exists, left as is; pass --force to rebuild it (its text is lost)", file=sys.stderr)
    return 0


def cmd_install(args) -> int:
    from .install import install_claude_code

    root = find_root(args.root or Path.cwd())
    for line in install_claude_code(root, Path(args.home) if args.home else Path.home(), args.dry_run):
        print(line)
    if args.dry_run:
        return 0
    print("Restart Claude Code in this repo; readback starts logging on the next session.")
    return 0


def _stop_reminder(store: Store, sid: str, payload: dict) -> None:
    """Block the first stop of a session that edited files without writing DEBRIEF.md."""
    d = store.session_dir(sid)
    marker = d / ".stop-reminded"
    debrief = d / "DEBRIEF.md"
    if payload.get("stop_hook_active") or marker.exists():
        return
    if debrief.exists() and PLACEHOLDER not in debrief.read_text(encoding="utf-8", errors="ignore"):
        return
    if not any(e.get("type") in ("file_edit", "file_create") for e in store.read(sid, EVENTS)):
        return
    marker.write_text(now() + "\n", encoding="utf-8")
    print(json.dumps({"decision": "block", "reason": STOP_REMINDER}))


def cmd_log(args) -> int:
    """Hook entry point. Never fails the agent: errors go to .readback/errors.log, exit is 0."""
    root = None
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}")
        root = find_root(payload.get("cwd") or Path.cwd())
        store = Store(root)
        agent = getattr(args, "agent", "claude-code")
        from .adapters import claude_code
        if payload.get("hook_event_name") == "SessionStart" and payload.get("source") in ("startup", "clear", None):
            sid = store.create_session(agent, claude_session=payload.get("session_id"))
        else:
            sid = store.ensure_session(agent)
        if payload.get("hook_event_name") == "Stop":
            _stop_reminder(store, sid, payload)
            return 0
        event = claude_code.to_event(payload, root)
        if event is not None:
            store.append_event(sid, event)
        if payload.get("hook_event_name") == "SessionStart":
            print(START_NUDGE)
    except Exception:  # noqa: BLE001 - a logging hook must never break the session
        try:
            base = (root or Path.cwd()) / ".readback"
            base.mkdir(exist_ok=True)
            import traceback

            msg, _ = redact(traceback.format_exc(limit=3))
            with open(base / "errors.log", "a", encoding="utf-8") as f:
                f.write(f"{now()} {msg}\n")
        except Exception:  # noqa: BLE001
            pass
    return 0


def build_parser():
    import argparse

    from .schema import CONFIDENCE, NOTE_TAGS, REVERSIBLE

    p = argparse.ArgumentParser(prog="readback", description="Pay down comprehension debt from coding agents.")
    p.add_argument("--version", action="version", version=f"readback {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("install", help="install the skill and merge the hooks into this repo's settings")
    s.add_argument("--agent", choices=ADAPTERS, required=True)
    s.add_argument("--root", help="repo root (default: nearest git root above the current directory)")
    s.add_argument("--dry-run", action="store_true", help="print what would change, change nothing")
    s.add_argument("--home", help=argparse.SUPPRESS)
    s.set_defaults(func=cmd_install)

    s = sub.add_parser("start", help="open a session for a task (or claim the one a hook opened)")
    s.add_argument("--task", required=True, help="the user's request in one line, in their words")
    s.add_argument("--depth", choices=("quick", "standard", "deep"), default="standard")
    s.add_argument("--model", help="model ID of the agent")
    s.add_argument("--agent", default="claude-code")
    s.add_argument("--root", help="repo root (default: nearest git root above the current directory)")
    s.set_defaults(func=cmd_start)

    s = sub.add_parser("log", help="hook entry point: read one hook payload from stdin, append an event")
    s.add_argument("--agent", choices=ADAPTERS, default="claude-code")
    s.set_defaults(func=cmd_log)

    s = sub.add_parser("decide", help="append a live decision; prints its ID")
    s.add_argument("--title", required=True)
    s.add_argument("--context", required=True, help="the situation that forced a choice")
    s.add_argument("--option", action="append", required=True, metavar="'NAME: TRADE-OFF'",
                   help="repeat for each option, including the one chosen (at least two)")
    s.add_argument("--choice", required=True, help="must equal one option's NAME")
    s.add_argument("--reason", required=True)
    s.add_argument("--confidence", choices=CONFIDENCE, required=True)
    s.add_argument("--reversible", choices=REVERSIBLE, required=True)
    s.add_argument("--file", action="append", help="path this decision touches; repeatable")
    s.add_argument("--supersedes", metavar="D-###", help="ID of an earlier decision this replaces")
    s.add_argument("--reconstructed", action="store_true",
                   help="written after the fact (during the report), not at decision time")
    s.add_argument("--root", help=argparse.SUPPRESS)
    s.set_defaults(func=cmd_decide)

    s = sub.add_parser("note", help="append an assumption, deferred item, open question or risk")
    s.add_argument("tag", choices=NOTE_TAGS)
    s.add_argument("text")
    s.add_argument("--file", action="append", help="related path; repeatable")
    s.add_argument("--root", help=argparse.SUPPRESS)
    s.set_defaults(func=cmd_note)

    s = sub.add_parser("report", help="write timeline.md and the DEBRIEF.md scaffold for a session")
    s.add_argument("--depth", choices=("quick", "standard", "deep"),
                   help="sections to include (default: the session's depth)")
    s.add_argument("--session", help="session ID (default: the current session)")
    s.add_argument("--force", action="store_true", help="rebuild DEBRIEF.md even if it exists")
    s.add_argument("--root", help=argparse.SUPPRESS)
    s.set_defaults(func=cmd_report)
    return p


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["log"] and all(a in ("--agent", "claude-code") for a in argv[1:]):
        return cmd_log(None)  # hook fast path: skip argparse, run on every tool call
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
