`repo-agent inspect` now takes `--min-severity {info,warn,error}`. It defaults to `info`, so normal output is unchanged. Findings below the chosen level are hidden from both the rich report and the `--json` output. The full test suite passes.

- **The flag** (`src/repo_agent/cli.py`): the filter runs only on what gets printed. The exit code is still worked out from every finding.
- **`--fix`** still gets the full list of findings, so the flag only changes what's displayed.
- **Tests** (`tests/test_cli.py`): three new tests, using a fake finding list with one finding at each severity:
  - JSON output with `warn` drops the info finding, and the exit code is still blocking.
  - The rich report with `error` shows only the error finding.
  - With no flag, all three findings are shown.

Only error findings make the exit code blocking, and error is the highest level, so the filter can never hide a finding that affects the exit code.