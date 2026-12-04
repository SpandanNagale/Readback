# Phase 1 test plan: readback on ML Agent

Goal: run the skill-only MVP on one real task and judge the DEBRIEF.md it
produces. Phase 1 is done when that DEBRIEF.md is one you would be happy to
show someone.

## The task

**Repo:** `ML Agent` (github.com/SpandanNagale/ML-Agent)

**Ship a reusable inference path with every generated pipeline.**

Today the generated training script saves only the fitted model
(`trained_model.joblib`). Preprocessing (dropping columns with too many nulls,
median/mode imputation, per-column label encoding) is fitted inline and then
thrown away; one shared `LabelEncoder` (`_le`) is refitted per column, so
the encodings cannot be reproduced. As a result nobody can score new rows, and
`bench/competitors/agent_competitor.py` has to copy the preprocessing logic
by hand (`_replicate_template_preprocessing`). The README lists this as a
known limitation.

Done when:

1. A pipeline generated from `TEMPLATE_CLASSIFICATION` or
   `TEMPLATE_REGRESSION` saves everything needed to predict on raw rows
   shaped like the input CSV (minus the target).
2. There is a way to call it on new raw rows and get predictions, including
   rows with a category value never seen in training.
3. `ExecutorValidatorAgent`'s model load/predict check still passes on a
   successful run.
4. A test proves (1) and (2) offline: fill a template with a small local CSV,
   run it with the venv interpreter, load the artifact, predict on held-out
   raw rows. No Ollama needed.
5. Existing tests in `tests/` still pass.

**Why this task:** it is real work you want done, it runs offline, and it
forces several real decisions the skill must log live, for example:

- how to bundle the preprocessing with the model (a scikit-learn `Pipeline`,
  a dict of fitted pieces, or a generated `predict` function);
- whether to keep the `trained_model.joblib` name and format the validator
  expects, or change the validator;
- what to do with unseen categories;
- which of the four templates are in scope (NLP and time series have their
  own preprocessing);
- whether to switch the benchmark competitor to the new path now or defer it.

## Before the session

1. **Clean starting point.** ML Agent currently has 7 modified files, an
   untracked `mcp_server.py` and a screen recording. Commit or stash your own
   work first so the debrief's diff contains only the agent's changes. (The
   skill does record files that were already modified, but this first run
   should test the main path, not that edge case.)
2. **Install the skill for your user, not the repo:** copy `skill/` to
   `~/.claude/skills/readback/` so nothing new appears in ML Agent's git
   status.
3. **Start a fresh Claude Code session in ML Agent.** Not this one: this
   session wrote the skill and would follow it from memory, which proves
   nothing.

## Run it twice: without and with the skill

Same commit, same prompt, same model, fresh session each time. Run B's
.gitignore line is the skill's own change; ignore it when comparing code.

```bash
# In ML Agent, after committing your own work (step 1 above)
git switch -c test/without-readback
mv ~/.claude/skills/readback ~/readback-skill-off     # skill off for run A
# Run A: fresh `claude` session, paste the prompt, answer questions the same way.
# At the end: type /cost and note tokens; save the agent's final reply as
#   readback/compare/A-summary.md
git add -A && git commit -m "test: run A (without readback)"

git switch main && git switch -c test/with-readback
mv ~/readback-skill-off ~/.claude/skills/readback     # skill back on
# Run B: fresh session, same prompt. Note /cost again. Save:
#   the final reply      -> readback/compare/B-summary.md
#   .readback/<s>/       -> readback/compare/B-session/   (copy the whole folder)
git add -A && git commit -m "test: run B (with readback)"
```

Bring back the `compare/` folder and both token counts. The comparison
covers the five questions below answered from each output, decisions
captured, token overhead, and how the two code changes differ.

## The session

Paste this prompt. It deliberately does not mention readback, so it tests
whether the skill triggers on its own:

> The training scripts generated from pipeline_templates.py only save the
> model, so there's no way to predict on new raw data, and
> bench/competitors/agent_competitor.py has to copy the preprocessing by hand.
> Make the classification and regression templates save a reusable inference
> path that works on raw rows, including unseen category values. Keep the
> executor validator's model check passing. Add an offline test that fills a
> template with a small CSV, runs it, and predicts on held-out raw rows.
> Existing tests must still pass.

- If the skill does **not** start a session before the first edit, note it
  as finding #1, stop, and rerun with `/readback standard` at the start.
- Answer questions the agent asks as you normally would. Do not mention the
  skill during the task.

## After the session: checks

Run from the ML Agent root. `<s>` is the session folder under `.readback/`.

| # | Check | How | Pass |
| - | ----- | --- | ---- |
| 1 | Session started before first edit | `<s>/decisions.md` header `started` is earlier than the first changed file's modification time | yes |
| 2 | Logs ignored by git | `.gitignore` has `.readback/`; `git status` shows no `.readback` files | yes |
| 3 | Decisions logged live | at least 2 entries with `logged: live` | ≥ 2 |
| 4 | Live is honest | each live entry's `ts` is earlier than the last modification of the files it lists | all |
| 5 | Decision quality | each entry has ≥ 2 options with trade-offs and a repo-specific reason (see decision-guide.md) | all |
| 6 | No file contents in logs | read `decisions.md` and `notes.md`: paths and names only, no code blocks | yes |
| 7 | No secrets | the command below prints `False` | `False` |
| 8 | Facts match git | change map files and line counts equal `git diff --numstat` plus untracked files | exact |
| 9 | Every "why" cites an ID | read DEBRIEF.md; count reasons without `D-###` | 0 |
| 10 | Labels shown | every decision in section 6 says `(live)` or `(reconstructed)` | all |
| 11 | Estimates labelled | every "with each alternative" line starts with `Estimate:` | all |
| 12 | Excerpts match disk | for 2 excerpts, compare to the file at the cited lines | exact |
| 13 | Standard sections | sections 1 to 12 present, TL;DR first | yes |
| 14 | Verify steps work | run section 10's commands; output matches "Expected" | yes |
| 15 | Final reply | gives the DEBRIEF.md path and the TL;DR, not the whole report | yes |

Check 7 uses `kaggle.json`, a real secret already in the repo, as the planted
key. It prints only `True` or `False`, never the key:

```bash
venv/Scripts/python.exe -c "import json,pathlib; k=json.load(open('kaggle.json'))['key']; print(any(k in p.read_text(errors='ignore') for p in pathlib.Path('.readback').rglob('*') if p.is_file()))"
```

## Reading it critically

Then answer these from DEBRIEF.md alone, without opening the code. Note the
time each takes:

1. What file do I call to predict on a new CSV, and with what?
2. Why was the bundling approach chosen over the alternatives?
3. What happens to a category value never seen in training?
4. Which templates were left out, and why?
5. How do I undo this whole change?

Each answer you cannot find in under a minute, or find but don't trust, is a
finding.

## Record findings

Write each failed check and each failed question into
`readback/phase1-findings.md` as: what happened, which SKILL.md rule should
have prevented it, and the proposed fix. Bring that file back here; the fixes
go into SKILL.md and the references before Phase 2.
