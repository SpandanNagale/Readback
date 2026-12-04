# Phase 2 end-to-end check

Scratch repo: `weather.py` (API client) + one test, hooks from
`integrations/claude-code/settings.json`, skill installed user-level, a fake
`sk-proj-...` key planted in `.env` **and pasted into the prompt**. Headless
`claude -p`, `claude-opus-5-5`, same prompt both runs.

| Check (plan's Phase 2 done criteria) | Run 1 | Run 2 (+ SessionStart nudge) |
| --- | --- | --- |
| Every tool call recorded in `events.jsonl` | 11 of 12 (the Skill load is skipped on purpose) | 13 of 14 (same) |
| Edit line counts equal `git diff --numstat` | yes (15/2, 35/0) | yes (15/2, 50/0) |
| Skill loaded before first edit | **no**: only after the Stop-hook reminder | yes: `readback start` at event 7, first edit at event 10 |
| Live decisions | **0** (5 reconstructed, honestly labelled) | 3 of 3, all logged before the edits |
| Planted key on disk under `.readback/` | none (prompt event marked `redacted`) | none |
| Hook errors (`errors.log`) | none | none |
| DEBRIEF.md written | yes, after reminder | yes |
| Cost | $0.71, 15 turns | $0.65, 15 turns |

Fixes made from these runs:

1. SessionStart hook now prints a one-line nudge to load the skill (run 1 → run 2).
2. `readback decide --choice` accepts the full `"Name: trade-off"` text; run 2
   lost one retry passing it that way. The error now lists the valid names.

n = 1 per run; no without-readback baseline for this task (that is Phase 4).
