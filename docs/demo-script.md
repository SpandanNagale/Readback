# Demo GIF script (about 30 seconds)

Record a terminal at about 100 columns with a large font. Save the result as `docs/demo.gif` and keep it under 5 MB.

**Before you record:**

- Use a small scratch repo with one Python file and one test, already committed.
- Run `python -m pip install -e .` from the readback clone, then clear the screen.

| Time | Show | Type or do |
| ---- | ---- | ---------- |
| 0–4 s | The repo is clean | `git status` |
| 4–8 s | Install | `python -m readback install --agent claude-code` (its four lines of output) |
| 8–18 s | A real task in Claude Code | `claude`, then a one-line task such as "add a --top N option and a test". Speed up the waiting by 4×. |
| 18–22 s | Decisions land live | In a second pane: `tail -f .readback/*/decisions.jsonl` as a `D-001` line appears before the first edit |
| 22–30 s | The result | `less .readback/*/DEBRIEF.md`: scroll from TL;DR to Change map to Decision records, and stop on a record with its `Estimate:` line |

Keep it quiet: no voiceover. Use one caption at the start ("readback: why, not just what") and one at the end ("pip install -e . && readback install").
