# T1 · Bug fix · Personal Tracker @ 6bf3090

**Prompt given to the agent (both conditions):**

> When an action unlocks an achievement whose XP reward pushes me over a level threshold, my level goes up but the app never shows the "Level up!" message. Fix it and add a regression test. Run the tests with `{PY} -m pytest -q`.

**Ground truth (known before the run):** `gamification.award_xp` computes `leveled_up` before `check_achievements()` adds achievement XP through `_unlock`, so a level gained from an achievement is never reported.
