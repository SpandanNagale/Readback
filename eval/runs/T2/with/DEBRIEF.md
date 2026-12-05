# Debrief: Add --min-severity to inspect

`rb-20261204-1109-qi0` · depth: standard · 2026-12-04

<!-- Built by `readback report`. Facts and logged decisions are filled in; replace every `agent:` placeholder. Any sentence that says why cites a D-###; consequences of rejected options start with Estimate:. -->

## 1. TL;DR

- **Built:** `repo-agent inspect --min-severity {info,warn,error}` (default `info`) hides lower-severity findings from both the rich report and `--json`; exit code and `--fix` still use every finding (D-001, D-002).
- **Status:** done; full suite passes.
- **Check first:** whether `--fix` should also skip hidden findings (D-002, medium confidence).

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / report built | 2026-12-04T11:09:52+05:30 / 2026-12-04T11:11:20+05:30 (1 min) |
| Base commit | `b84031f985a5` |
| Files touched | 3: 3 changed, 0 added, 0 deleted |
| Lines | +57 / −3 |
| Tests run | `cat >> tests/test_cli.py <<'EOF' def _fake_collect(repo, cfg, *, run_tier2, tim…`: exit 0 |
| Decisions | 2 live, 0 reconstructed |
| Hook events | 1 prompts, 5 reads, 4 edits, 3 commands, 0 errors |
| Excluded (already modified before session) | `.gitignore` |

## 3. Change map

| File | Status | Lines | What changed | Why | Decisions |
| ---- | ------ | ----- | ------------ | --- | --------- |
| `README.md` | M | +3 −0 | Flag added to the inspect usage block | Keeps the flag list current; states the display-only semantics of D-001/D-002 | none logged |
| `src/repo_agent/cli.py` | M | +8 −3 | New `--min-severity` arg; `_run_inspect` builds `shown` and passes it to `render`/`to_json` | One filter point, exit code and `--fix` untouched (D-001, D-002) | D-001, D-002 |
| `tests/test_cli.py` | M | +46 −0 | 5 tests: JSON filter, rich filter, default shows all, exit code unchanged, bad level rejected | Pins the behaviour chosen in D-001 | none logged |

## 4. Flow diagram

```mermaid
flowchart LR
  C[collect + tier3] --> F[findings]
  F --> S["shown = severity >= min (NEW)"]
  S --> O{--json?}
  O -->|yes| J[to_json]
  O -->|no| R[render]
  F --> X[run_fix / exit code]
```

## 5. Key function walkthroughs

**`_run_inspect`** (`src/repo_agent/cli.py:155-156`)

```python
    min_sev = Severity[args.min_severity.upper()]
    shown = [f for f in findings if f.severity >= min_sev]
```

`Severity` is an `IntEnum`, so `>=` gives the threshold. argparse `choices` (line 51) are derived from the enum, so an unknown level is a usage error before this runs. `findings` (unfiltered) still feeds `run_fix` and the `is_blocking` exit check (D-001, D-002).

## 6. Decision records

### D-001 · Filter findings in cli._run_inspect, display-only (live)

- **Context:** render() and to_json() both take the findings list; exit code and --fix use the same list
- **Options considered:**
  - Filter in cli before render/to_json: one place, exit code and --fix keep the full list
  - Add min_severity param to render and to_json: two signatures change, duplicated filtering
- **Choice:** Filter in cli before render/to_json
- **Reason:** Single filter point; exit code computed from unfiltered list satisfies the no-change requirement
- **Confidence / reversible:** high / easy
- **Files:** `src/repo_agent/cli.py`
- **With each alternative:**
  - Add min_severity param to render and to_json: Estimate: same behaviour, two signatures change and `webcli`/other callers would need to know about the param; more code for no gain.

### D-002 · --fix still sees all findings (live)

- **Context:** Request says hide from report; silent on --fix
- **Options considered:**
  - Pass full list to run_fix: --min-severity stays purely a display filter
  - Pass filtered list to run_fix: fix loop skips hidden findings
- **Choice:** Pass full list to run_fix
- **Reason:** Request frames the flag as hiding output; exit codes reflecting every finding suggests behaviour is unaffected
- **Confidence / reversible:** medium / easy
- **Files:** `src/repo_agent/cli.py`
- **With each alternative:**
  - Pass filtered list to run_fix: Estimate: one-word change; fix loop would ignore hidden warn/info findings, making the flag change behaviour, not just output.

## 7. Assumptions

- [assumption] Hidden-everything case renders the 'Repo looks clean' panel; acceptable since the user asked to hide them · `src/repo_agent/report.py`


## 8. Not done and known gaps

None. Note: since `error` is the top level, a hidden finding can never be blocking, so the exit-code test confirms equality with the unfiltered run rather than a masked blocker.

## 9. Risks

| Risk | Where | Why it matters | Mitigation |
| ---- | ----- | -------------- | ---------- |

None.

## 10. How to verify

Commands run this session:

- `cat >> tests/test_cli.py <<'EOF' def _fake_collect(repo, cfg, *, run_tier2, timeout): from repo_agent.findings import Finding, Severity, Tier return [Finding(tier=Tier.GIT, key=f"k-{s.name.lower()}",…` → exit 0

`"<home>/OneDrive/Desktop/VS code/Fun project/Plumb/.venv/Scripts/python.exe" -m pytest -q` → all pass. Manually: `repo-agent inspect --json --min-severity error` lists only `"severity": "error"` entries.

## 11. How to undo

```bash
git checkout b84031f985a5 -- README.md src/repo_agent/cli.py tests/test_cli.py
```

Side effects to reverse: None.

## 12. Reading order

`src/repo_agent/cli.py` (lines 51, 153-161), then the new tests at the end of `tests/test_cli.py`.
