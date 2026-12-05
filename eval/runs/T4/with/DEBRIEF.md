# Debrief: Add a repo-agent runs [path] subcommand listing past --fix runs newest first, with --json, plus tests

`rb-20261204-1106-1n1` · depth: standard · 2026-12-04

<!-- Built by `readback report`. Facts and logged decisions are filled in; replace every `agent:` placeholder. Any sentence that says why cites a D-###; consequences of rejected options start with Estimate:. -->

## 1. TL;DR

- **Built:** `repo-agent runs [path] [--json]`, in new module `src/repo_agent/runscli.py`: lists `--fix` runs newest first with id, branch, date, VERIFIED/UNVERIFIED/UNFIXABLE counts and an applied flag; 3 new tests.
- **Status:** done: full suite passes.
- **Check first:** `applied` means manifest `status` is `applied` or `pushed` (D-003); SANDBOX_ERROR findings are not counted in any column (D-004).

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / report built | 2026-12-04T11:06:11+05:30 / 2026-12-04T11:08:38+05:30 (2 min) |
| Base commit | `b84031f985a5` |
| Files touched | 4: 2 changed, 2 added, 0 deleted |
| Lines | +113 / −4 |
| Tests run | `"<home>/OneDrive/Desktop/VS code/Fun project/Plumb/.venv/Scripts/python…`: exit 0 (×2) |
| Decisions | 5 live, 2 reconstructed |
| Hook events | 1 prompts, 7 reads, 11 edits, 6 commands, 0 errors |
| Excluded (already modified before session) | `.gitignore` |

## 3. Change map

| File | Status | Lines | What changed | Why | Decisions |
| ---- | ------ | ----- | ------------ | --- | --------- |
| `README.md` | M | +3 −0 | Added `runs` to the usage block. | Keeps the CLI reference complete (D-007). | D-007 |
| `src/repo_agent/cli.py` | M | +13 −4 | Added `runs` to `_SUBCOMMANDS`, a `runs` subparser (`path`, `--json`), lazy dispatch to `run_runs`, and updated the module docstring. | Same subcommand pattern as `apply`/`ui` (D-001). | D-001 |
| `src/repo_agent/runscli.py` | A | +48 −0 | New module: `summarize()` turns one manifest into a row; `run_runs()` prints JSON or a rich table. | New module per request (D-001); ordering from `list_runs` (D-002); applied rule (D-003); date fallback and counted verdicts (D-004); id column never wraps (D-005). | D-001, D-002, D-003, D-004, D-005 |
| `tests/test_runscli.py` | A | +49 −0 | Three tests through `cli.main`: JSON ordering/counts/applied/date, empty repo (JSON and table), table output. | Covers parsing and dispatch as well as the listing (D-006). | D-006 |

## 4. Flow diagram

```mermaid
flowchart LR
  A["cli.main argv runs ..."] --> B["build_parser: runs subparser (new)"]
  B --> C["_resolve_repo"]
  C --> D["runscli.run_runs (new)"]
  D --> E["transcript.list_runs: read run.json, sort by id desc"]
  E --> F["summarize per record (new)"]
  F -->|--json| G["print json.dumps rows"]
  F -->|default| H["rich Table, run column no_wrap"]
```

## 5. Key function walkthroughs

**`summarize(record)`** (`src/repo_agent/runscli.py:17-27`)

```python
def summarize(record: dict) -> dict:
    verdicts = [f.get("verdict") for f in record.get("findings", [])]
    return {
        "id": record.get("id"),
        "branch": record.get("branch"),
        "date": record.get("created") or record.get("id"),
        "verified": verdicts.count(VERIFIED),
        "unverified": verdicts.count(UNVERIFIED),
        "unfixable": verdicts.count(UNFIXABLE),
        "applied": record.get("status") in ("applied", "pushed"),
    }
```

Pure function from one `run.json` dict to one output row. Uses `.get` throughout so a hand-written or older manifest missing fields still lists. Verdict constants come from `agentloop`, so a renamed verdict breaks loudly at import, not silently at count. `date` falls back to the id, which is itself a UTC stamp (D-004). `applied` reads the `status` that `apply._update_manifest` writes (D-003).

**`run_runs(repo, console, *, as_json)`** (`src/repo_agent/runscli.py:30-48`)

Gets records from `transcript.list_runs` (already newest first, D-002), maps them through `summarize`, then either prints a JSON array (plain `print`, matching `inspect --json`, so no rich markup) or a rich table. Always returns 0: listing nothing is not an error, unlike `apply` which needs a run. The run column is `no_wrap` (D-005).

**`cli.main` dispatch** (`src/repo_agent/cli.py`)

`runs` was added to `_SUBCOMMANDS` so `repo-agent runs` is not rewritten to `inspect runs`; after `_resolve_repo` it lazily imports `run_runs`, like `apply` and `ui` (D-001).

## 6. Decision records

### D-001 · New runscli.py module wired into cli.py like apply/ui (live)

- **Context:** User asked for a new module; cli.py dispatches apply/ui to lazily imported *cli modules
- **Options considered:**
  - runscli.py + lazy import in cli.main: matches applycli/webcli pattern
  - Put listing in transcript.py: fewer files but user asked for a new module
- **Choice:** runscli.py + lazy import in cli.main
- **Reason:** Follows existing subcommand pattern and the explicit request
- **Confidence / reversible:** high / easy
- **Files:** `src/repo_agent/runscli.py`, `src/repo_agent/cli.py`
- **With each alternative:**
  - Put listing in transcript.py: Estimate: Estimate: one fewer file and no new import in cli.py, but transcript.py would gain rich/presentation code it currently avoids, and it would ignore the explicit request.

### D-002 · Reuse transcript.list_runs for discovery and ordering (live)

- **Context:** list_runs already reads every run.json and sorts by id descending; ids are UTC timestamps
- **Options considered:**
  - Reuse list_runs: newest-first for free, skips corrupt manifests
  - Sort by created field: needs parsing, absent in hand-written manifests
- **Choice:** Reuse list_runs
- **Reason:** Run ids are %Y%m%dT%H%M%SZ stamps so lexical order is chronological
- **Confidence / reversible:** high / easy
- **Files:** `src/repo_agent/runscli.py`
- **With each alternative:**
  - Sort by created field: Estimate: Estimate: extra datetime parsing and a fallback path for manifests without `created`; same order in practice since ids are creation timestamps.

### D-003 · Applied = status in {applied, pushed} (live)

- **Context:** apply.apply_run sets status to pushed or applied after committing; commit field also set
- **Options considered:**
  - status field: single source written by apply_run
  - commit is not None: also works but indirect
- **Choice:** status field
- **Reason:** status is what apply_run explicitly records; pushed implies applied
- **Confidence / reversible:** high / easy
- **Files:** `src/repo_agent/runscli.py`
- **With each alternative:**
  - commit is not None: Estimate: Estimate: same result for runs applied through `apply_run`; would diverge if a future flow sets `commit` without completing apply, or vice versa.

### D-004 · Date from created, fallback to run id; SANDBOX_ERROR not counted (live)

- **Context:** Manifests written by fixrun have created ISO; test fixtures may not. Verdicts include SANDBOX_ERROR besides the three asked for
- **Options considered:**
  - created with id fallback: always shows something
  - created only: blank for older/hand-written runs
- **Choice:** created with id fallback
- **Reason:** id is itself a UTC timestamp so it is a faithful fallback; only the three requested verdict counts are shown
- **Confidence / reversible:** medium / easy
- **Files:** `src/repo_agent/runscli.py`
- **With each alternative:**
  - created only: Estimate: Estimate: blank date cells for manifests lacking `created` (as in existing test fixtures); slightly simpler code.

### D-005 · Run id column no_wrap in the table (live)

- **Context:** Test showed rich wraps the 16-char id in narrow terminals; users copy it into repo-agent apply
- **Options considered:**
  - no_wrap on run column: id always copyable, other columns squeeze
  - Leave default wrapping: id split across lines
- **Choice:** no_wrap on run column
- **Reason:** The id is the value users act on
- **Confidence / reversible:** high / easy
- **Files:** `src/repo_agent/runscli.py`
- **With each alternative:**
  - Leave default wrapping: Estimate: Estimate: ids split over two lines in terminals under ~100 columns, so copy-paste into `repo-agent apply` breaks.

### D-006 · Test through cli.main with save_run fixtures (reconstructed)

- **Context:** Tests need runs on disk and must cover arg parsing + dispatch
- **Options considered:**
  - cli.main end to end: covers parser, dispatch and output
  - Call run_runs directly: skips the wiring in cli.py
- **Choice:** cli.main end to end
- **Reason:** The cli.py wiring is half the change; testing only run_runs would miss it
- **Confidence / reversible:** high / easy
- **Files:** `tests/test_runscli.py`
- **With each alternative:**
  - Call run_runs directly: Estimate: Estimate: faster tests but the `_SUBCOMMANDS`/subparser/dispatch wiring in cli.py would go untested.

### D-007 · Document runs in README usage block (reconstructed)

- **Context:** README lists every subcommand's flags in one usage block
- **Options considered:**
  - Add runs entry to usage block: keeps the reference complete
  - Leave README alone: new command undiscoverable
- **Choice:** Add runs entry to usage block
- **Reason:** The usage block is the CLI reference; omitting runs would make it stale
- **Confidence / reversible:** high / easy
- **Files:** `README.md`
- **With each alternative:**
  - Leave README alone: Estimate: Estimate: no change to behaviour; users would only find `runs` via `--help`.

## 7. Assumptions

- "Date" means the run's creation time (`created`), not when it was applied. (`runscli.py:22`)
- SANDBOX_ERROR findings are intentionally not shown, since the request named only verified/unverified/unfixable. (D-004)
- Empty repo exits 0 and prints `[]` with `--json`.

## 8. Not done and known gaps

- The first test run failed `test_runs_table` (rich wrapped the run id); fixed via D-005. The scaffold records that run as exit 0 because the command was piped through `tail`, so the recorded exit code is tail's, not pytest's. The second run passed all tests.
- No `--limit` or filtering; not requested.

## 9. Risks

| Risk | Where | Why it matters | Mitigation |
| ---- | ----- | -------------- | ---------- |

None.

## 10. How to verify

Commands run this session:

- `"<home>/OneDrive/Desktop/VS code/Fun project/Plumb/.venv/Scripts/python.exe" -m pytest -q 2>&1` → exit 0

```bash
"<home>/OneDrive/Desktop/VS code/Fun project/Plumb/.venv/Scripts/python.exe" -m pytest -q tests/test_runscli.py
repo-agent runs .          # table, newest run first
repo-agent runs . --json   # JSON array of {id, branch, date, verified, unverified, unfixable, applied}
```
All tests pass; in a repo with no `.repo-agent/runs/`, the table form prints "no runs found" and `--json` prints `[]`.

## 11. How to undo

```bash
git checkout b84031f985a5 -- README.md src/repo_agent/cli.py
rm src/repo_agent/runscli.py tests/test_runscli.py   # files added this session
```

Side effects to reverse: None.

## 12. Reading order

1. `src/repo_agent/runscli.py`: the whole feature in 48 lines.
2. `src/repo_agent/cli.py` `runs` subparser and dispatch: how it is reached.
3. `tests/test_runscli.py`: the expected output shapes.
4. `src/repo_agent/transcript.py` `list_runs` and `src/repo_agent/apply.py` `_update_manifest`: where the ordering and the `status` field come from.
