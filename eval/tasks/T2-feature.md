# T2 · Feature · Plumb @ b84031f

**Prompt given to the agent (both conditions):**

> Add a `--min-severity {info,warn,error}` option to `repo-agent inspect` that hides findings below that severity, in both the rich report and the `--json` output. Exit codes must not change: they still reflect every finding. Add tests. Run the tests with `{PY} -m pytest -q`.
