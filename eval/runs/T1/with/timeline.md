# Timeline: Level-up message missing when achievement XP crosses level threshold; fix + regression test

`rb-20261204-1106-m2c` · claude-code · started 2026-12-04T11:06:11+05:30

| Time | What |
| ---- | ---- |
| **2026-12-04** | |
| 11:06:11 | session start (startup) |
| 11:06:14 | prompt: “When an action unlocks an achievement whose XP reward pushes me over a level threshold, my level goes up but the app never shows the "Level up!" message. Fix i…” |
| 11:06:20 | shell `git ls-files && git diff` → exit 0 |
| 11:06:23 | read `gamification.py` |
| 11:06:32 | shell `(readback start --task "When an action unlocks an achievement whose XP reward pushes me over a level threshold, my leve…` → exit 0 |
| 11:06:33 | read `tests/test_app.py` |
| 11:06:33 | read `tests/conftest.py` |
| 11:06:42 | shell `python -m readback decide --title "Compute leveled_up after achievement unlocks in award_xp" --context "award_xp compar…` → exit 0 |
| 11:06:42 | **D-001** decided: Compute leveled_up after achievement unlocks in award_xp → Move comparison after check_achievements in award_xp (live) |
| 11:06:47 | edit `gamification.py` +1 −1 |
| 11:06:51 | edit `tests/test_app.py` +17 −0 |
| 11:06:52 | edit `tests/test_app.py` +2 −0 |
| 11:06:59 | test `<eval-work>/venv-pt/Scripts/python.exe -m pytest -q -k leve…` → exit 0 |
| 11:07:05 | **D-002** decided: Regression test calls award_xp directly instead of via a route → Unit test on award_xp (reconstructed) |
