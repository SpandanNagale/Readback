# Debrief: Move unsupported-figure checking from keel/render.py into keel/figures.py, no behaviour change

`rb-20261204-1103-f97` · depth: quick · 2026-12-04

<!-- Built by `readback report`. Facts and logged decisions are filled in; replace every `agent:` placeholder. Any sentence that says why cites a D-###; consequences of rejected options start with Estimate:. -->

## 1. TL;DR

- **Built:** Moved the unsupported-figure helpers (`_numbers_in` through `_unverified_figure_bullets`, plus `_NUM_RE`, `_THRESHOLD_RE`, `_FIGURE_RE`, `_YEARISH`, `_COMPARATOR_BEFORE`, `_QUANTITY_AFTER`) out of `keel/render.py` into the new `keel/figures.py`, without changing the code. `render.py` went from 1,174 to 1,012 lines.
- **Status:** done. All 272 tests pass.
- **Check first:** the import block at the top of `keel/render.py`. It imports `_numbers_in` and `_YEARISH` back into `render` so that `evals/run_evals.py` can still reach them as `render.*` (D-001).

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / report built | 2026-12-04T11:03:41+05:30 / 2026-12-04T11:04:34+05:30 (1 min) |
| Base commit | `abec99763664` |
| Files touched | 2: 1 changed, 1 added, 0 deleted |
| Lines | +182 / −169 |
| Tests run | no tests run |
| Decisions | 2 live, 0 reconstructed |
| Hook events | 1 prompts, 2 reads, 0 edits, 4 commands, 0 errors |
| Excluded (already modified before session) | `.gitignore` |

## 3. Change map

| File | Status | Lines | What changed | Why | Decisions |
| ---- | ------ | ----- | ------------ | --- | --------- |
| `keel/figures.py` | A | +175 −0 | New module. Holds lines 539–705 of the old `render.py` as they were, plus a docstring and the `re` and `SessionState` imports. | The user asked for this split. `_slot_number_blob` moved too, because it sits inside the requested range (D-002). | D-001, D-002 |
| `keel/render.py` | M | +7 −169 | Removed the figure helpers and added `from keel.figures import (...)` for the five names that are still used. | Imports the helpers back so that callers inside `render.py` and the evals' `render._numbers_in` / `render._YEARISH` keep working unchanged (D-001). | D-001 |

## 8. Not done and known gaps

- The scaffold says "no tests run" because the hooks did not record the pytest run. It did run (`pytest -q`, exit 0, 272 passed), and I left the scaffold's facts as they were.
- `evals/run_evals.py:207` has a comment that says `render._scrub_unsupported_figures`. That name still works through the import back into `render`, so I left the comment alone.
- Stale docs: none found. The README does not mention these helpers.

## 10. How to verify

No tests were run this session.

- `"<python>" -m pytest -q` should print `272 passed`.
- `git diff keel/render.py` should show only removed lines plus the new import block.
- To compare the moved code, diff the removed lines against `keel/figures.py` from line 9 on. Blank lines should be the only difference.
