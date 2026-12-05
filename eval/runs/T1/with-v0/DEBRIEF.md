# Debrief: Level up message not shown when achievement XP pushes over level threshold; fix and add regression test

`rb-20261204-1053-d1w` · depth: quick · 2026-12-04

<!-- Built by `readback report`. Facts and logged decisions are filled in; replace every `agent:` placeholder. Any sentence that says why cites a D-###; consequences of rejected options start with Estimate:. -->

## 1. TL;DR

- **Built:** `award_xp` now checks for a level-up after achievement XP has been added, so the "Level up!" message shows when an achievement's XP pushes you to the next level (D-001). Added a regression test.
- **Status:** done
- **Check first:** `gamification.py` `award_xp`: `leveled_up` is now computed after `check_achievements()`.

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / report built | 2026-12-04T10:53:24+05:30 / 2026-12-04T10:54:07+05:30 (1 min) |
| Base commit | `6bf30904a012` |
| Files touched | 2: 2 changed, 0 added, 0 deleted |
| Lines | +16 / −1 |
| Tests run | no tests run |
| Decisions | 1 live, 0 reconstructed |
| Hook events | 1 prompts, 2 reads, 3 edits, 4 commands, 0 errors |
| Excluded (already modified before session) | `.gitignore` |

## 3. Change map

| File | Status | Lines | What changed | Why | Decisions |
| ---- | ------ | ----- | ------------ | --- | --------- |
| `gamification.py` | M | +1 −1 | Moved the `leveled_up` comparison below `check_achievements()` in `award_xp` | `_unlock` adds achievement XP and raises the level inside `check_achievements`, so the old comparison missed it (D-001) | D-001 |
| `tests/test_app.py` | M | +15 −0 | Added `test_level_up_reported_when_achievement_xp_crosses_threshold` | Regression test: 15 XP from the action keeps you at level 1, and the two finance achievements (+40) take you to level 2 (D-001) | D-001 |

## 8. Not done and known gaps

- [deferred] Only tasks.py flashes 'Level up!'; other award_xp callers and direct check_achievements calls (skills.py, habits.py) show no level-up message. Not changed.
- The scaffold says "no tests run" because pytest ran through the venv's python.exe from Bash, which the hook didn't recognise as a test run. I did run it: without the fix, the new test failed (1 failed, 5 passed). With the fix, all 6 tests passed.
- Stale docs: None (the `award_xp` docstring is still accurate).

## 10. How to verify

No tests were run this session.

`<eval-work>/venv-pt/Scripts/python.exe -m pytest -q` should report `6 passed`. Reverting `gamification.py` should make `test_level_up_reported_when_achievement_xp_crosses_threshold` fail.
