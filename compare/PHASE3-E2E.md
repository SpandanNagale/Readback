# Phase 3 end-to-end check: install to DEBRIEF.md

Plan check: *install-to-DEBRIEF takes under 5 minutes on a fresh repo.*

## Setup

- Fresh git repo with one commit: `textstats.py` (19 lines) and one test.
- `python -m readback install --agent claude-code` run in the repo.
- Headless Claude Code (`claude -p`, model claude-opus-5-5, `acceptEdits`) given the task: *"Add a --top N option to textstats.py that also prints the N most common words with their counts, one per line, most common first. Add tests; the existing test must pass."*

## Result

| Check | Result |
| ----- | ------ |
| `install` time | 0.1 s; added 6 hooks to `.claude/settings.local.json`, `.readback/` to `.gitignore`, copied the skill |
| Install → finished DEBRIEF.md | **57 s** (target: under 5 min) |
| Agent cost / turns | $0.54 / 11 |
| Skill loaded and session started before the first edit | yes |
| Decisions | 1 live (logged 5 s before the edit), 0 reconstructed |
| Notes | 1 assumption (output format) |
| `agent:` placeholders left in DEBRIEF.md | 0 |
| Change-map line counts vs `git diff --numstat` | match: `textstats.py` +10 −1, `tests/test_textstats.py` +17 −0 |
| Pre-existing `.gitignore` change | excluded from the change map, listed under "Excluded" |
| Hook errors (`errors.log`) | none; the hook ran through the quoted interpreter path `"C:/Program Files/…/python.exe"` |

The agent picked depth `quick` (sections 1, 2, 3, 8, 10) on its own for this small change.

## Problems found and fixed

1. **Unreadable test commands.** The agent wrote the test file and ran pytest in one Bash call (`cd "<repo>" && cat >> tests/… <<'EOF' … python -m pytest -q tests`). The report showed its first 80 characters, which were the `cd` and the heredoc. The report now shows the step that runs the tests (`python -m pytest -q tests`) and drops a leading `cd <dir> &&` from other commands.
2. **False test run.** The agent's `python - <<'EOF'` script that filled DEBRIEF.md mentioned "pytest" inside a string, so the hook logged it as a test run. Test detection now needs a step of the command to *start* with a known runner (optionally after env vars and `python -m`, `npx`, `uv run`, `poetry run`). Replaying the logged commands through the new check: the real test run stays a test run and the script becomes a plain command. 8 new adapter tests cover this.

## Left as is

- The test-file change-map row says "Requested by the user; exercises the D-001 parsing path". "Decisions" is "none logged", because the test file was written through a Bash heredoc that the hooks see only as a command, and no decision lists it. Git still catches the file. The skill tells the agent to cite or log a decision for such rows; here it only partly did.
- Both problems above were found in this run, so its saved `events.jsonl` still holds the false test run. Sessions logged from now on are classified correctly.
