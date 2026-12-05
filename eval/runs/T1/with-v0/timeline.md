# Timeline: Level up message not shown when achievement XP pushes over level threshold; fix and add regression test

`rb-20261204-1053-d1w` · claude-code · started 2026-12-04T10:53:24+05:30

| Time | What |
| ---- | ---- |
| **2026-12-04** | |
| 10:53:25 | session start (startup) |
| 10:53:27 | prompt: “When an action unlocks an achievement whose XP reward pushes me over a level threshold, my level goes up but the app never shows the "Level up!" message. Fix i…” |
| 10:53:31 | shell `git ls-files && git diff` → exit 0 |
| 10:53:34 | read `gamification.py` |
| 10:53:42 | shell `(readback start --task "Level up message not shown when achievement XP pushes over level threshold; fix and add regress…` → exit 0 |
| 10:53:46 | read `tests/test_app.py` |
| 10:53:53 | shell `python -m readback decide --title "Compute leveled_up after achievement XP in award_xp" --context "award_xp compares ol…` → exit 0 |
| 10:53:53 | **D-001** decided: Compute leveled_up after achievement XP in award_xp → Move comparison below check_achievements in award_xp (live) |
| 10:53:54 | edit `gamification.py` +1 −1 |
| 10:53:57 | edit `tests/test_app.py` +13 −0 |
| 10:53:58 | edit `tests/test_app.py` +2 −0 |
| 10:54:04 | shell `PY=<eval-work>/venv-pt/Scripts/python.exe; git stash push g…` → exit 0 |
| 10:54:07 | note [deferred]: Only tasks.py flashes 'Level up!'; other award_xp callers and direct check_achievements calls (skills.py, habits.py) sh… |
