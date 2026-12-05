I fixed it, and the regression test fails without the fix and passes with it. The full suite now passes: `6 passed`.

**Cause:** `award_xp` in `gamification.py` decided whether you levelled up *before* running `check_achievements()`. That function adds achievement XP and recalculates your level, so a level gained from that XP was saved but never reported.

**Fix** (`gamification.py:85-86`): check for achievements first, then compare levels.

```python
    unlocked = check_achievements()  # may add achievement XP, so compare levels after
    leveled_up = stats.level > old_level
```

**Test** (`tests/test_app.py`, `test_level_up_reported_when_achievement_xp_crosses_threshold`): it starts at 30 XP, still level 1. Logging a project idea gives +10 XP, bringing it to 40 and still level 1. The "first project" achievement then adds +15, reaching 55 and level 2. The test checks that `leveled_up` is now true.

**Still not shown elsewhere:** only marking a task done (`blueprints/tasks.py`) shows "Level up!". The finance, gym, journal, projects, profile and habits pages ignore `leveled_up`, and skills and habits also call `check_achievements()` directly, which reports no level change at all. So levelling up from those actions still shows no message. I can add the message there too if you want it.