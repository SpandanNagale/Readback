`repo-agent runs [path]` now lists past `--fix` runs, newest first. The full test suite passes: 137 tests, including 3 new ones.

**Files:**
- **`src/repo_agent/runscli.py`** (new): reads the saved runs with the existing `list_runs`, which already returns them newest first. Each row has the run ID, branch, date, counts of verified, unverified and unfixable findings, and whether the run was applied.
- **`src/repo_agent/cli.py`**: registers the `runs` subcommand with a `path` argument and `--json`.
- **`tests/test_runscli.py`** (new): checks the newest-first order, the per-run counts, the applied flag, the table output, and an empty repo with and without `--json`.
- **`README.md`**: adds the new command to the usage block.

**How it decides:**
- **Applied:** a run counts as applied if its status is `applied` or `pushed`.
- **Counts:** findings that ended in a sandbox error aren't in any of the three counts, since you asked only for verified, unverified and unfixable.
- **Date:** comes from the run's `created` field, or the run ID if that's missing. The table shows it to the minute and `--json` gives the full timestamp.
- **Empty repo:** with no runs, it prints "no runs found" and exits 0. `--json` prints `[]`.

The first test run caught the table wrapping run IDs in a narrow terminal, so the ID column now never wraps. That keeps IDs whole for copying into `repo-agent apply`.

I haven't committed anything.