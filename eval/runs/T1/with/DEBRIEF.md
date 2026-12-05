# Debrief: Level-up message missing when achievement XP crosses level threshold; fix + regression test

`rb-20261204-1106-m2c` · depth: standard · 2026-12-04

<!-- Built by `readback report`. Facts and logged decisions are filled in; replace every `agent:` placeholder. Any sentence that says why cites a D-###; consequences of rejected options start with Estimate:. -->

## 1. TL;DR

- **Built:** `award_xp` now decides `leveled_up` after achievement unlocks, so a level crossed by achievement XP shows "Level up!" (D-001). Regression test added (D-002).
- **Status:** done: full suite 6 passed; new test fails without the fix.
- **Check first:** `gamification.py:85-86`, the two swapped lines.

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / report built | 2026-12-04T11:06:11+05:30 / 2026-12-04T11:07:05+05:30 (1 min) |
| Base commit | `6bf30904a012` |
| Files touched | 2: 2 changed, 0 added, 0 deleted |
| Lines | +20 / −1 |
| Tests run | `<eval-work>/venv-pt…`: exit 0 |
| Decisions | 1 live, 1 reconstructed |
| Hook events | 1 prompts, 3 reads, 3 edits, 4 commands, 0 errors |
| Excluded (already modified before session) | `.gitignore` |

## 3. Change map

| File | Status | Lines | What changed | Why | Decisions |
| ---- | ------ | ----- | ------------ | --- | --------- |
| `gamification.py` | M | +1 −1 | `leveled_up` computed after `check_achievements()` instead of before | Achievement XP added by `_unlock` was ignored by the level comparison (D-001) | D-001 |
| `tests/test_app.py` | M | +19 −0 | New test `test_level_up_reported_when_achievement_xp_crosses_threshold` + `date` import | Pins the bug: action XP stays below level 2, achievement XP crosses it (D-002) | D-002 |

## 4. Flow diagram

```mermaid
flowchart LR
  R[route e.g. /update_task_status] --> A[award_xp: add action XP, set level]
  A --> C[check_achievements -> _unlock adds reward XP, sets level]
  C --> L["leveled_up = level > old_level (moved here)"]
  L --> F[tasks.py flash 'Level up!']
```

## 5. Key function walkthroughs

**`award_xp`** (`gamification.py:74-87`)

```python
    unlocked = check_achievements()
    leveled_up = stats.level > old_level  # after unlocks: achievement XP can cross the threshold
    return stats, leveled_up, unlocked
```

`_unlock` mutates the same `UserStats` row (`get_stats()` returns the session's identity-mapped object), so `stats.level` already includes achievement XP once `check_achievements()` returns. Comparing after that call covers both sources of XP (D-001).

## 6. Decision records

### D-001 · Compute leveled_up after achievement unlocks in award_xp (live)

- **Context:** award_xp compares level to old_level before check_achievements() adds achievement XP, so a level crossed by achievement XP is never reported; only tasks.py reads leveled_up
- **Options considered:**
  - Move comparison after check_achievements in award_xp: one-line fix in the shared function, all callers get it
  - Have _unlock return a level-up flag and thread it through check_achievements: larger change to return shapes
  - Patch tasks.py to recompare levels itself: symptom fix, other callers stay wrong
- **Choice:** Move comparison after check_achievements in award_xp
- **Reason:** Root cause is ordering in the shared function; smallest diff, no interface change
- **Confidence / reversible:** high / easy
- **Files:** `gamification.py`
- **With each alternative:**
  - Have _unlock return a level-up flag and thread it through check_achievements: Estimate: ~15 lines across two functions and changed return shapes for `check_achievements` callers (habits.py, skills.py); same behaviour.
  - Patch tasks.py to recompare levels itself: Estimate: similar size, but `award_xp` keeps returning a wrong flag for any future caller that reads it.

### D-002 · Regression test calls award_xp directly instead of via a route (reconstructed)

- **Context:** Only /update_task_status shows the flash; reaching tasks_10 through it needs 10 Done tasks plus XP tuning
- **Options considered:**
  - Unit test on award_xp: small setup, asserts the leveled_up flag every caller gets
  - Route test via tasks flash text: tests the visible message, much heavier setup
- **Choice:** Unit test on award_xp
- **Reason:** Bug and fix live in award_xp; the flash just reads leveled_up
- **Confidence / reversible:** medium / easy
- **Files:** `tests/test_app.py`
- **With each alternative:**
  - Route test via tasks flash text: Estimate: ~20 more lines to seed 9 Done tasks and tune XP; would also cover the flash string, but slower to read and more brittle.

## 7. Assumptions

None.

## 8. Not done and known gaps

- Only `blueprints/tasks.py:59` shows a level-up message; other routes (finance, gym, habits, journal, projects, profile) ignore `leveled_up`, so they still never show "Level up!". Not in scope; say if you want it.
- Level-ups caused by `check_achievements()` called directly (habits.py:71, skills.py:61) are not reported anywhere.
- Section 10 lists the `-k level_up` command as exit 0: that exit code is from the piped `tail` in a compound command. Seen results: full suite 6 passed with fix; `-k level_up` failed (1 failed) with `gamification.py` stashed.

## 9. Risks

| Risk | Where | Why it matters | Mitigation |
| ---- | ----- | -------------- | ---------- |

None.

## 10. How to verify

Commands run this session:

- `<eval-work>/venv-pt/Scripts/python.exe -m pytest -q -k level_up 2>&1` → exit 0

`<eval-work>/venv-pt/Scripts/python.exe -m pytest -q` → `6 passed`.

## 11. How to undo

```bash
git checkout 6bf30904a012 -- gamification.py tests/test_app.py
```

Side effects to reverse: None.

## 12. Reading order

1. `gamification.py:74-87`: the fix.
2. `tests/test_app.py`: last test, the regression case.
