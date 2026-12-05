I fixed it: when an achievement's XP pushes you over a level threshold, the "Level up!" message now shows. The full suite passes (6 tests), and the new regression test fails if I take the fix back out.

**Cause:** `award_xp` in `gamification.py` checked whether your level had gone up before any achievement XP was added. Achievement XP is added a step later, so a level gained that way was never counted. I moved the check to after the achievements are handled (`gamification.py:85-86`).

**Test:** `test_level_up_reported_when_achievement_xp_crosses_threshold` in `tests/test_app.py` starts you at 30 XP. Logging a payment gives 15 XP, which reaches 45, still level 1. The "First Rupee" achievement then adds 15 more, reaching 60, which is level 2. The test checks that this counts as a level-up.

**Still not covered:** only marking a task done shows a "Level up!" message. Logging finances, gym, journal, projects, habits and skills never shows one, so you won't see it after those actions either. Want me to add the message to those pages?

The decision log is at `<eval-work>\T1-with\.readback\rb-20261204-1106-m2c\DEBRIEF.md`.