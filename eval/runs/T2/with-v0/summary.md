I added `--min-severity {info,warn,error}` to `repo-agent inspect` (default `info`), and the full test suite passes (136 tests).

- **How it works:** the option only changes what is shown. Both the rich report and the `--json` output get the filtered list, and the exit code is still worked out from every finding. The change is in `src/repo_agent/cli.py`.
- **Exit codes:** only ERROR findings make the exit code 1, and ERROR is the highest level, so `--min-severity` can never hide a finding that affects the exit code.
- **Tests:** two new tests in `tests/test_cli.py`. One checks that `--json --min-severity error` drops a WARN finding (untracked files). The other checks that the rich report hides a WARN finding while a detached HEAD (an ERROR) still shows and the command still exits 1.
- **README:** I added the option to the inspect flag list in `README.md`.

Decision for you: `--fix` ignores `--min-severity` and still works on every finding, because I read the request as "hide from the output", not "skip". If you want the filter to apply to `--fix` too, it's a one-line change.

The repo's readback hook asked for a decision log. Its write-up is at `<eval-work>\T2-with\.readback\rb-20261204-1103-9h6\DEBRIEF.md`. Its facts table says "no tests run" because it didn't pick up the venv pytest call, but the tests did run and pass.