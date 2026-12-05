# readback v0.1 evaluation

**Claim tested:** a developer who reads `DEBRIEF.md` understands the agent's work measurably better than one who reads the agent's normal final summary, at an acceptable token cost.

**Short answer:**
- **Comprehension:** better in every one of the 5 tasks: 6.8/8 against 4.2/8 on average.
- **Cost:** too high. Sessions cost 68% more in dollars and used 144% more tokens, against a target of under 15%.
- **Sample size:** this is a small study with model readers. Treat these numbers as early evidence, not proof.

## Design

- **Tasks:** 5 real tasks across 3 of the author's repos, one of each kind. Specs are in [`tasks/`](tasks/).
  - **T1 bug fix:** Personal Tracker
  - **T2 feature:** Plumb
  - **T3 refactor:** Keel
  - **T4 new module:** Plumb
  - **T5 dependency change:** Personal Tracker
- **Conditions:** each task ran twice from the same commit, with headless Claude Code (`claude-opus-5-5`, `acceptEdits`), each in a fresh `git clone`:
  - **with:** `readback install` run first;
  - **without:** no hooks, and the Skill tool disabled.
- **Quizzes:** 8 questions per task (3 on what changed, 3 on why, 2 on verify and undo), written before any run. They are in [`quizzes/`](quizzes/).
- **Reader** (`claude-sonnet-5-5`): sees only the output, which is `DEBRIEF.md` for `with` and the agent's final reply for `without`. It answers "not stated" when the output doesn't say. It has no code, no tools, no plugins and no user settings.
- **Grader** (`claude-opus-5-5`): sees the questions, the reader's answers, the real diff and the agent's session transcript. It never sees the output or knows the condition. It scores each answer 1, 0.5 or 0, and a reason with no basis in the transcript scores 0.
- **Repeats:** each output was read and graded 3 times with fresh models. The tables show the mean, with the range of the 3 in brackets.
- **Scripts:** [`run.py`](run.py), [`grade.py`](grade.py) and [`summarize.py`](summarize.py), all standard-library Python. The outputs, decision logs and grades are in [`runs/`](runs/), with local paths replaced. Diffs and transcripts contain the evaluated repos' code and are not published.

## Results

### Comprehension (score out of 8; the 3 repeats in brackets)

| Task | without | with | Difference |
| ---- | ------- | ---- | ---------- |
| T1 bug fix | 4.17 (4.0–4.5) | 6.83 (6.5–7.0) | +2.67 |
| T2 feature | 4.00 (4.0–4.0) | 6.67 (6.5–7.0) | +2.67 |
| T3 refactor | 3.67 (3.5–4.0) | 6.50 (6.0–7.0) | +2.83 |
| T4 new module | 4.50 (4.5–4.5) | 7.17 (7.0–7.5) | +2.67 |
| T5 dependency | 4.50 (4.5–4.5) | 6.67 (6.0–7.0) | +2.17 |
| **Mean** | **4.17** | **6.77** | **+2.60** |

By question group (mean over tasks):

| Group | without | with |
| ----- | ------- | ---- |
| What changed (/3) | 2.10 | 3.00 |
| Why (/3) | 1.23 | 2.27 |
| Verify and undo (/2) | 0.83 | 1.50 |

The biggest gain is on **why**, which is what readback exists for. The plain summaries mostly said what changed and left the reasons out, so readers answered "not stated" (0 points).

### Other metrics from the plan

| Metric | Result |
| ------ | ------ |
| Decision capture | `with`: 14 decisions in `decisions.jsonl` (2, 2, 1, 7, 2). `without`: 10 decisions with a stated reason in the final replies (1, 3, 1, 3, 2), counted by the grader model. |
| Live share | 11 of 14 decisions (79%) logged live; 3 reconstructed at the end, and labelled so |
| Event completeness | 11 of 14 changed files (79%) had a hook edit event. The other 3 were written through shell commands (a heredoc in T2, a Python script moving 170 lines in T3), which hooks see only as commands. Git still caught all of them: every changed file is in every change map. |
| Token overhead | +144% total tokens (5.15M with, 2.11M without), mostly cache reads |
| Cost overhead | **+68%** ($3.93 with, $2.34 without). Per task: T1 +8%, T2 +95%, T3 +88%, T4 +91%, T5 +84%. Target was under 15%: **missed**. |
| Output length | `DEBRIEF.md` averaged 993 words; the final replies averaged 165. That is 6 times as much to read. |
| Time to answer "why X?" | Not measured: the readers were models. It needs human readers. |
| Secret leaks | No keys were planted in this study. The test suite plants 12 key types through every write path and checks that none reaches disk, and the Phase 2 end-to-end run leaked nothing. |

## What changed during the study

The first 3 `with` runs (v0, kept in `runs/*/with-v0`) showed that the agent picked `quick` depth for itself every time. Quick has no decision records section, so reasons the agent had logged never reached the reader: T1 v0 scored 0 on two of the "why" questions despite a live decision with its rejected option.

Two fixes followed, and every `with` run was redone:

1. **Depth:** the skill says depth is the user's choice. Two of the next five runs still chose `quick`, because the agent was passing the argument when it loaded the skill itself. Those two runs are kept as v1 and not graded. The skill description and the start-of-session reminder now say to load the skill with no argument. After that, all `with` runs used `standard`.
2. **Test detection:** test runs started through a variable (`$PY -m pytest`) were not detected. Any `<exe> -m pytest` now counts as a test run.

Because of this, the final `with` runs used two skill wordings. T1, T3 and T4 ran after fix 1; T2 and T5 ran after fix 2. The code is otherwise the same. The v0 scores (5.0, 5.5, 5.0) are lower than the final ones, mostly on "why".

## Limits of this study

- **Small sample:** 5 tasks, one run per condition per task. Agent runs vary; a second run of the same task could change its numbers.
- **Model readers and graders:** they come from the same model family as the agent being evaluated. Human readers are the next step, and the reading packets are the files in `runs/`.
- **Length confound:** `DEBRIEF.md` is about 6 times longer than the summary, and some of the gain is simply more text to find answers in. The quiz asks for what a reviewer needs, so length is part of the trade-off, not separate from it. But this study does not separate "more" from "better".
- **The grader sees the transcript,** which in the `with` condition includes the `readback decide` calls. The reasons are therefore easier to verify there. Reasons that appear only in the `without` agent's messages or thinking also count, because the grader sees those too.
- **Same environment for both conditions:** both ran with the author's normal Claude Code user setup, including plugins.
- **The author picked the tasks.** They are real, but not a random sample.

## Raw numbers

Everything above comes from [`runs/metrics.json`](runs/metrics.json) and the `grade-*.json` files, which hold every answer and grade with its one-line justification.
