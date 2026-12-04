# readback

Pay down comprehension debt from coding agents.

Coding agents write code faster than developers can understand it. Their end-of-task summaries say *what* changed, written from memory. readback makes the agent leave an honest record instead: each design decision logged with its rejected options **at the moment it is made**, every tool call recorded by hooks, and a `DEBRIEF.md` at the end that lets you explain, change and defend the code without rereading the diff.

> Status: pre-release (Phase 2 of 8). Claude Code only. Measured results come with v0.1.

## What you get

Each session writes one folder, `.readback/<session-id>/` (gitignored):

| File | Written by | Contents |
| ---- | ---------- | -------- |
| `session.json` | `readback start` or the SessionStart hook | task, model, base commit, files already modified |
| `events.jsonl` | hooks, automatically | prompts, file reads and edits with line counts, commands with exit codes, test runs, errors |
| `decisions.jsonl` | the agent, via `readback decide` | context, options with trade-offs, choice, reason, confidence, reversibility, `live` or `reconstructed` |
| `notes.jsonl` | the agent, via `readback note` | assumptions, deferred work, open questions, risks |
| `DEBRIEF.md` | the agent, at the end | TL;DR, change map, flow diagram, walkthroughs, decision records, gaps, risks, verify and undo steps |

File contents are never logged, only paths and line counts. Every write passes through a secret redactor. Nothing leaves your machine.

## Install (Claude Code)

```bash
git clone <this repo> && cd readback
python -m pip install -e .                       # stdlib only, no dependencies
cp -r skill ~/.claude/skills/readback            # the skill
```

Then merge [`integrations/claude-code/settings.json`](integrations/claude-code/settings.json) into your project's `.claude/settings.json` to turn on automatic event logging. Without the hooks the skill still logs decisions; events are then rebuilt from git.

The hooks call `python -m readback`, so `python` on your PATH must be the interpreter you installed into.

## Commands

```text
readback start --task "..." [--depth quick|standard|deep] [--model ID]
readback decide --title ... --context ... --option "Name: trade-off" --option ... --choice Name
                --reason ... --confidence high|medium|low --reversible easy|moderate|hard [--file PATH]
                [--supersedes D-###] [--reconstructed]
readback note assumption|deferred|question|risk "text" [--file PATH]
readback log --agent claude-code      # hook entry point, reads the hook payload on stdin
```

## Known limits

- A bare 32-character hex key with no name next to it looks like a hash and is not redacted; `"key": ...`, `API_KEY=...` and known vendor formats are.
- Each hook call costs about 75 ms on Windows, half of it Python startup.
- Two agent sessions running at once in the same repo share one current session.

## License

MIT
