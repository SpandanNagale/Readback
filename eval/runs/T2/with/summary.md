I added `--min-severity {info,warn,error}` to `repo-agent inspect`, and the full test suite passes with 5 new tests in `tests/test_cli.py`.

The debrief is at `<eval-work>\T2-with\.readback\rb-20261204-1109-qi0\DEBRIEF.md`.

**TL;DR**
- **Built:** `repo-agent inspect --min-severity {info,warn,error}` (default `info`) hides findings below that level in both the normal report and `--json`. The exit code and `--fix` still use every finding.
- **Status:** done; full suite passes.
- **Check first:** whether `--fix` should also skip the hidden findings.

**For you to decide:**
- **`--fix`:** right now it still sees the hidden findings, because the option was described as hiding output. If you want it to act only on the findings shown, that's a one-word change in `src/repo_agent/cli.py`.
- **"Repo looks clean" message:** if every finding is filtered out, the report shows this message even when findings exist.
- **README:** I added the new option to the `inspect` options list.