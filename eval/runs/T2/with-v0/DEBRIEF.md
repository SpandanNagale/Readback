# Debrief: Add --min-severity to inspect

`rb-20261204-1103-9h6` · depth: quick · 2026-12-04

<!-- Built by `readback report`. Facts and logged decisions are filled in; replace every `agent:` placeholder. Any sentence that says why cites a D-###; consequences of rejected options start with Estimate:. -->

## 1. TL;DR

- **Built:** `repo-agent inspect --min-severity {info,warn,error}` (default `info`) hides lower-severity findings in both the rich report and `--json`; the exit code and `--fix` still see every finding (D-001).
- **Status:** done; full suite passed (136 tests).
- **Check first:** whether `--fix` should also respect `--min-severity`; for now it does not (D-001, confidence medium).

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / report built | 2026-12-04T11:03:40+05:30 / 2026-12-04T11:05:12+05:30 (2 min) |
| Base commit | `b84031f985a5` |
| Files touched | 3: 3 changed, 0 added, 0 deleted |
| Lines | +29 / −3 |
| Tests run | no tests run |
| Decisions | 1 live, 0 reconstructed |
| Hook events | 1 prompts, 5 reads, 7 edits, 4 commands, 0 errors |
| Excluded (already modified before session) | `.gitignore` |

## 3. Change map

| File | Status | Lines | What changed | Why | Decisions |
| ---- | ------ | ----- | ------------ | --- | --------- |
| `README.md` | M | +3 −0 | Added `--min-severity` to the inspect flag list | The doc listed every inspect flag and would otherwise be stale; it states the exit-code rule from D-001 | none logged |
| `src/repo_agent/cli.py` | M | +7 −3 | New `--min-severity` arg (choices built from `Severity`); `_run_inspect` passes a filtered `shown` list to `render`/`to_json` | Filtering happens only at display, so the exit code and `--fix` still count every finding (D-001) | D-001 |
| `tests/test_cli.py` | M | +19 −0 | Two tests: JSON hides a WARN at `error`; the rich report hides a WARN while a detached HEAD still renders and still exits 1 | Covers both outputs and the exit-code rule of D-001 | none logged |

## 8. Not done and known gaps

- `--fix` ignores `--min-severity` (D-001); that is a guess about what you want.
- Because ERROR is the top severity and is the only blocking one, `--min-severity` can never hide a blocking finding, so no test can show a hidden finding changing the exit code.
- The scaffold says "no tests run": readback didn't detect the venv pytest call. The suite did run and pass (136 passed).

## 10. How to verify

No tests were run this session.

`"<home>/OneDrive/Desktop/VS code/Fun project/Plumb/.venv/Scripts/python.exe" -m pytest -q`: every test passes.
By hand: `repo-agent inspect --no-run --min-severity error` in a repo with untracked files shows no untracked-files row.
