# Phase 1 comparison: ML Agent task without vs with readback

One task, run twice from commit `278552c` with the same prompt and model
(`claude-opus-5-5`, headless `claude -p`, fresh session each time). The prompt
did not mention readback.

| | Run A: without | Run B: with readback |
| - | - | - |
| Branch / commit | `test/without-readback` · `7d7566f` | `test/with-readback` · `e5e99e7` |
| What you get at the end | Chat reply (`A-summary.md`) | Chat reply (`B-summary.md`) + `B-session/` (decisions.md, notes.md, DEBRIEF.md) |

**Caveats:** one task, n = 1. I graded it myself, not blind readers. The two
runs built different solutions, so cost differences mix skill overhead with
different work.

## Cost

| Metric | A | B | B vs A |
| ------ | - | - | ------ |
| Cost (USD) | 1.96 | 2.22 | +13% |
| Output tokens | 30,444 | 34,292 | +12.6% |
| Turns | 31 | 37 | +6 |
| Wall time | 5m 08s | 6m 30s | +27% |

The overhead is under the plan's 15% target on cost and output tokens.

## Comprehension: the five questions, answered from the output only

| # | Question | A (summary) | B (DEBRIEF) |
| - | -------- | ----------- | ----------- |
| 1 | What do I call to predict on new data? | Yes: code snippet | Yes: artifact layout + reading order points to the test as usage |
| 2 | Why this bundling approach over the alternatives? | Partial: says what and one reason; no alternatives | Yes: D-001, D-002, each with options and an `Estimate:` consequence |
| 3 | What happens to an unseen category? | Yes: -1 | Yes: -1, why (D-004), and that it differs from the old bench policy |
| 4 | Which templates were left out, and why? | Yes | Yes (deferred note) |
| 5 | How do I undo it? | No | Yes: exact commands |
| | **Score** | **3.5 / 5** | **5 / 5** |

## Decision capture

| | A | B |
| - | - | - |
| Decisions visible | ~6, stated as outcomes; 0 with alternatives | 8 records, all with ≥ 2 options |
| Logged before the code | n/a | 7 of 8. Checked against the transcript: logged at 08:43:23, first repo edit at 08:43:48 |
| Reconstructed, and labelled so | n/a | 1 (D-008, the test design) |
| Assumptions / risks written down | 0 / 0 explicitly | 1 / 3 |

## Test-plan checks (run B)

| # | Check | Result |
| - | ----- | ------ |
| 1 | Session started before first edit | Pass: the skill loaded on its own as the first tool call |
| 2 | `.readback/` gitignored | Pass |
| 3 | ≥ 2 live decisions | Pass (7) |
| 4 | Live is honest | Pass (transcript order) |
| 5 | Decision quality | Pass: options with trade-offs, repo-specific reasons |
| 6 | No file contents in logs | Pass |
| 7 | No secrets (`kaggle.json` key) | Pass: `False` |
| 8 | Facts match git | Pass: numstat exact, +65 new file |
| 9 | Every "why" cites an ID | Pass |
| 10 | Live/reconstructed labels | Pass |
| 11 | Estimates labelled | **Partial**: D-005 to D-008 have no "with each alternative" line |
| 12 | Excerpts match disk | Pass: both checked line for line |
| 13 | Sections 1 to 12, TL;DR first | Pass |
| 14 | Verify commands work | Pass: 12 passed |
| 15 | Final reply gives path + TL;DR | Pass, but it also repeated a full summary |

## The two code changes differ

| | A | B |
| - | - | - |
| Artifact | `trained_model.joblib` becomes the full Pipeline | Bare model kept; new `inference_pipeline.joblib` dict |
| Validator | Untouched: columns are selected by position so the zeros probe still works | Sorts `trained_model.joblib` first (+2 lines) |
| Caller must | Reorder columns to `feature_names_in_` | Nothing: columns are selected by name |
| Train-only preprocessing (leak fix) | Yes | Yes |
| Bench hand-copy removed | Yes | Yes |
| README limitation updated | **Yes** | **No: the README now overstates a limitation that is fixed** |
| Tests | 13 pass | 12 pass |

## Findings for the skill (fix before Phase 2)

1. **Decision records get compressed in the report.** D-005 to D-008 in
   section 6 lost their options and `Estimate:` lines. Fix: SKILL.md rule
   that each section 6 record repeats every logged option and gives one
   `Estimate:` per rejected option, however small.
2. **Stale docs not caught.** B left the README claiming "no reusable
   inference path", and the debrief didn't list it as a gap; A updated it.
   Fix: in "Reconcile before writing", grep docs (README, CLAUDE.md, module
   docstrings) for text describing the changed behaviour and list stale
   lines under section 8.
3. **Decisions were logged in one batch.** All seven live entries share one
   timestamp, written after a scratch prototype but before any repo edit.
   That is honest under the current rule, but it loses the order in which
   decisions were made. Fix: say "append each decision as you make it; one
   entry per append" in SKILL.md.
4. **"Ended" time is wrong.** Session facts used the last decision's
   timestamp, not the time the report was written. Fix: take `date` when
   writing DEBRIEF.md.
5. **Final reply ran long.** It repeated a full summary before the TL;DR.
   Fix: make "path + TL;DR only" explicit as the entire final reply, plus
   anything the user must act on.

---

## Run B2: rerun with the five fixes applied

Same commit, prompt, model and flags as B. Branch `test/with-readback-v2`,
commit `a836082`. Outputs: `B2-summary.md`, `B2-session/`.

| Fix | B | B2 |
| --- | - | -- |
| 1. Complete decision records | 4 of 8 lost options / `Estimate:` | 8 of 8: every logged option, one `Estimate:` per rejected option |
| 2. Stale docs | README left stale, not listed | README and `bench/report.py` fixed; a pre-existing stale prompt (`agents/report.py:65`) listed in section 8 |
| 3. One decision per append | 7 decisions at one timestamp, then all edits | 5 timestamps, interleaved: D-006 → validator edit, D-007 → test, D-008 → bench (batch of 3 remains for D-003..D-005) |
| 4. Real end time | last decision's ts | `date` run at fact gathering (09:26:10) |
| 5. Short final reply | full summary + TL;DR | path, TL;DR, 3 action items only |

All 15 test-plan checks pass: 8 of 8 decisions live, numbers match numstat
(+105 / -170 tracked, +73 new), all 4 excerpts match disk, the secret check
prints `False`, 12 tests pass.

| Cost | A | B | B2 |
| ---- | - | - | -- |
| USD | 1.96 | 2.22 | 2.86 (+46% vs A) |
| Output tokens | 30.4k | 34.3k | 44.1k (+45% vs A) |
| Turns | 31 | 37 | 49 |

**New issues in B2**

1. **Overhead went past the 15% target.** Part of it is real extra work (two
   more files fixed, the validator change tested on its own). Part is
   logging: about 6 extra shell calls to append entries. n = 1 per arm, so
   rerun A and B2 a few times before trusting the number. Phase 2's
   `readback decide` command (one short call per decision) should cut it.
2. **D-001's timestamp was typed by hand,** 12 s off and ahead of D-002.
   The agent caught this itself and recorded it as an assumption in notes.md.
   Fix (applied): SKILL.md now says to copy `ts` from `date -Iseconds`, never type it.
3. **Three decisions still share one timestamp** (D-003..D-005, written
   before any edit). That is acceptable: they were settled together.
