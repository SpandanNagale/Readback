I added `repo-agent runs [path] [--json]` in a new module, `src/repo_agent/runscli.py`, plus 3 tests in `tests/test_runscli.py`. The full suite passes.

- **What it shows:** past `--fix` runs, newest first, with run ID, branch, date, counts of verified, unverified and unfixable findings, and whether the run was applied. With no runs it prints "no runs found" (or `[]` with `--json`) and exits 0.
- **Applied:** a run counts as applied when `repo-agent apply` recorded it as applied or pushed.
- **Date:** this is when the run was created, not when it was applied. If a run has no creation time, its ID is shown instead, since the ID is a UTC timestamp.
- **Not counted:** findings whose sandbox failed (`SANDBOX_ERROR`) don't appear in any of the three counts, because you asked only for those three.
- **Run ID never wraps:** the first test run failed because the table split the run ID across two lines in a narrow terminal. I stopped that column from wrapping, since people copy the ID into `repo-agent apply`.

I also added `runs` to the usage block in `README.md` and tidied the docstring in `cli.py`.

The design notes are in `<eval-work>/T4-with/.readback/rb-20261204-1106-1n1/DEBRIEF.md`. One thing to correct there: it records both test runs as exit 0, but the first one actually failed. That exit code came from `tail` in the pipe, not from pytest.

Nothing is committed yet.