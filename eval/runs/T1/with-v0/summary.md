I fixed the missing "Level up!" message and added a regression test. All 6 tests pass, and the new test fails without the fix.

**Cause:** `award_xp` in `gamification.py` checked whether your level had gone up before the achievement check ran. The achievement check is where the achievement's XP gets added and the level raised, so a level-up from that XP was never counted.

**Fix:** a one-line move in `award_xp`. It now checks for a level-up after the achievements have been checked and their XP added.

**Test:** `test_level_up_reported_when_achievement_xp_crosses_threshold` in `tests/test_app.py`. It logs ₹1,500 of revenue. That action's 15 XP alone leaves you at level 1. The two revenue achievements it unlocks add 40 more, which reaches level 2. The test checks that a level-up is reported.

One thing you may want to change: only marking a task as Done actually shows "Level up!". Logging revenue, gym sessions, habits, journal entries, projects and skills never show it, even when your level goes up. I left those alone.

A decision log and debrief are in `<eval-work>\T1-with\.readback\rb-20261204-1053-d1w\DEBRIEF.md`. It says no tests ran because the logging tool didn't recognise the test command; they did run, with the results above. The one-line change to `.gitignore` was already there before this session.