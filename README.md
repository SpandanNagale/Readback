# readback

Pay down comprehension debt from coding agents.

Coding agents write code faster than developers can understand it. Their end-of-task summaries say *what* changed, written from memory. readback makes the agent leave an honest record instead: each design decision logged with its rejected options **at the moment it is made**, every tool call recorded by hooks, and a `DEBRIEF.md` at the end that lets you explain, change and defend the code without rereading the diff.

> Status: pre-release (Phase 3 of 8). Claude Code only. Measured results come with v0.1.

## What you get

Each session writes one folder, `.readback/<session-id>/` (gitignored):

| File | Written by | Contents |
| ---- | ---------- | -------- |
| `session.json` | `readback start` or the SessionStart hook | task, model, base commit, files already modified |
| `events.jsonl` | hooks, automatically | prompts, file reads and edits with line counts, commands with exit codes, test runs, errors |
| `decisions.jsonl` | the agent, via `readback decide` | context, options with trade-offs, choice, reason, confidence, reversibility, `live` or `reconstructed` |
| `notes.jsonl` | the agent, via `readback note` | assumptions, deferred work, open questions, risks |
| `timeline.md` | `readback report` | the three logs above merged in time order |
| `DEBRIEF.md` | `readback report` writes the facts, the agent the explanations | TL;DR, change map, flow diagram, walkthroughs, decision records, gaps, risks, verify and undo steps |

File contents are never logged, only paths and line counts. Every write passes through a secret redactor. Nothing leaves your machine.

## Install (Claude Code)

```bash
git clone <this repo> && cd readback
python -m pip install -e .                       # stdlib only, no dependencies
cd /path/to/your/repo
python -m readback install --agent claude-code
```

`install` copies the skill to `~/.claude/skills/readback` and adds the hooks to the repo's `.claude/settings.local.json` (your personal, gitignored settings). It keeps every setting and hook already there, adds its own once, and changes nothing if that file is not valid JSON. The hooks call the interpreter you installed into by its full path. Restart Claude Code in the repo afterwards.

Then work as usual. The skill starts a session before the first edit; to choose the report depth yourself, run `/readback quick`, `/readback standard` or `/readback deep`. Without the hooks the skill still logs decisions and the report takes file changes from git. [`integrations/claude-code/settings.json`](integrations/claude-code/settings.json) has the hook block for merging by hand.

## Commands

```text
readback install --agent claude-code   # skill + hooks for this repo
readback start --task "..." [--depth quick|standard|deep] [--model ID]
readback decide --title ... --context ... --option "Name: trade-off" --option ... --choice Name
                --reason ... --confidence high|medium|low --reversible easy|moderate|hard [--file PATH]
                [--supersedes D-###] [--reconstructed]
readback note assumption|deferred|question|risk "text" [--file PATH]
readback report [--depth quick|standard|deep] [--force]   # timeline.md + DEBRIEF.md scaffold
readback log --agent claude-code      # hook entry point, reads the hook payload on stdin
```

## Known limits

- A bare 32-character hex key with no name next to it looks like a hash and is not redacted; `"key": ...`, `API_KEY=...` and known vendor formats are.
- Each hook call costs about 75 ms on Windows, half of it Python startup.
- A test run is a command step that starts with a known runner (`pytest`, `python -m pytest`, `npm test`, `go test`, `cargo test` and others); custom scripts such as `make check` count as plain commands.
- `install` reads the skill from the cloned repo, so it needs the `pip install -e` install above.
- Two agent sessions running at once in the same repo share one current session.

## License

MIT
