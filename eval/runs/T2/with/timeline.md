# Timeline: Add --min-severity to inspect

`rb-20261204-1109-qi0` · claude-code · started 2026-12-04T11:09:52+05:30

| Time | What |
| ---- | ---- |
| **2026-12-04** | |
| 11:09:52 | session start (startup) |
| 11:09:54 | prompt: “Add a `--min-severity {info,warn,error}` option to `repo-agent inspect` that hides findings below that severity, in both the rich report and the `--json` outpu…” |
| 11:10:00 | read `src/repo_agent/cli.py` |
| 11:10:03 | read `src/repo_agent/findings.py` |
| 11:10:04 | read `src/repo_agent/report.py` |
| 11:10:09 | read `tests/test_cli.py` |
| 11:10:16 | shell `(readback start --task "Add a --min-severity {info,warn,error} option to repo-agent inspect that hides findings below t…` → exit 0 |
| 11:10:23 | shell `python -m readback decide --title "Filter findings in cli._run_inspect, display-only" --context "render() and to_json()…` → exit 0 |
| 11:10:23 | **D-001** decided: Filter findings in cli._run_inspect, display-only → Filter in cli before render/to_json (live) |
| 11:10:23 | **D-002** decided: --fix still sees all findings → Pass full list to run_fix (live) |
| 11:10:27 | edit `src/repo_agent/cli.py` +2 −0 |
| 11:10:29 | edit `src/repo_agent/cli.py` +5 −2 |
| 11:10:30 | edit `src/repo_agent/cli.py` +1 −1 |
| 11:11:10 | test `cat >> tests/test_cli.py <<'EOF' def _fake_collect(repo, cfg, *, run_tier2, timeout): from repo_agent.findings import F…` → exit 0 |
| 11:11:16 | read `README.md` |
| 11:11:19 | edit `README.md` +3 −0 |
| 11:11:20 | note [assumption]: Hidden-everything case renders the 'Repo looks clean' panel; acceptable since the user asked to hide them |
