# Debrief: Move unsupported-figure checking from keel/render.py into keel/figures.py

`rb-20261204-1106-5kb` · depth: standard · 2026-12-04

## 1. TL;DR

- **Built:** Moved `_NUM_RE`, `_THRESHOLD_RE`, `_numbers_in`, `_slot_number_blob`, `_FIGURE_RE`, `_YEARISH`, `_COMPARATOR_BEFORE`, `_QUANTITY_AFTER`, `_num_val`, `_figure_is_supported`, `_qualitative_for`, `_scrub_unsupported_figures` and `_unverified_figure_bullets` out of `keel/render.py` and into the new `keel/figures.py`, without changing them. `render.py` imports back the names it and `evals/run_evals.py` use (D-001).
- **Status:** done. `pytest -q` gives 272 passed.
- **Check first:** the `from keel.figures import (...)` block in `keel/render.py:31-37`.

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / report built | 2026-12-04T11:06:11+05:30 / 2026-12-04T11:07:25+05:30 (1 min) |
| Base commit | `abec99763664` |
| Files touched | 2: 1 changed, 1 added, 0 deleted |
| Lines | +184 / −169 |
| Tests run | `"<python>" -m pytest -q 2>&1`: exit 0 (×3) |
| Decisions | 1 live, 0 reconstructed |
| Hook events | 1 prompts, 1 reads, 0 edits, 5 commands, 0 errors |
| Excluded (already modified before session) | `.gitignore` |

## 3. Change map

| File | Status | Lines | What changed | Why | Decisions |
| ---- | ------ | ----- | ------------ | --- | --------- |
| `keel/figures.py` | A | +177 −0 | New module: a docstring, imports (`re`, `SessionState`) and the old render.py lines 539–705, copied byte for byte | Requested split. The import style follows D-001 | D-001 |
| `keel/render.py` | M | +7 −169 | Removed the figure block and added an import of 5 names from `keel.figures` | Keeps every `render.<name>` reference working (D-001) | D-001 |

## 4. Flow diagram

```mermaid
flowchart LR
  A[render._assemble_and_validate] --> B[figures._scrub_unsupported_figures NEW MODULE]
  A --> C[figures._slot_number_blob]
  D[render._build_open_questions] --> E[figures._unverified_figure_bullets]
  F[evals/run_evals.py] -->|render._numbers_in, render._YEARISH re-exported| G[keel.figures]
```

## 5. Key function walkthroughs

No function body changed. Each moved function is identical to its old version in `abec99763664:keel/render.py:553-705`. The only new code is the import block (`keel/render.py:31-37`):

```python
from keel.figures import (  # noqa: F401  (_numbers_in, _YEARISH used by evals)
    _YEARISH,
    _numbers_in,
    _scrub_unsupported_figures,
    _slot_number_blob,
    _unverified_figure_bullets,
)
```

## 6. Decision records

### D-001 · Keep render.<name> access working via explicit import of moved helpers (live)

- **Context:** render.py uses _scrub_unsupported_figures, _slot_number_blob, _unverified_figure_bullets; evals/run_evals.py calls render._numbers_in and render._YEARISH
- **Options considered:**
  - Import used names into render: evals untouched, render namespace unchanged for callers
  - Update evals to import from keel.figures: cleaner, but touches an extra file
- **Choice:** Import used names into render
- **Reason:** Smallest diff; existing render.<name> references keep working so behaviour is unchanged
- **Confidence / reversible:** high / easy
- **Files:** `keel/render.py`, `keel/figures.py`
- **With each alternative:**
  - Update evals to import from keel.figures: Estimate: about 3 more changed lines in `evals/run_evals.py`, and `render.py` would no longer import `_numbers_in`/`_YEARISH`. Any outside code that still used `render._numbers_in` would break.

## 7. Assumptions

- `keel.models` does not import `keel.render`, so the new module cannot create an import cycle. This was checked by running the tests and importing `evals.run_evals`.

## 8. Not done and known gaps

- I did not move the other internals that `render.py` no longer uses. No docs mention these helpers; I checked every `*.md` file for the names, and none were stale.

## 9. Risks

| Risk | Where | Why it matters | Mitigation |
| ---- | ----- | -------------- | ---------- |
| Code that monkeypatches `render._num_val` and similar names would no longer have an effect | `keel/render.py` | `figures.py` uses its own copies of these names | No tests do this, and the full suite passes |

## 10. How to verify

Commands run this session:

- `"<python>" -m pytest -q 2>&1` → exit 0

Run `"<python>" -m pytest -q`. It should print `272 passed`. Then run `python -c "import evals.run_evals as e; print(e.render._numbers_in('1,000 and 5'))"`. It should print `{'1000', '5'}`.

## 11. How to undo

```bash
git checkout abec99763664 -- keel/render.py
rm keel/figures.py   # files added this session
```

Side effects to reverse: None.

## 12. Reading order

1. `keel/figures.py`, the moved code.
2. `keel/render.py:31-37`, the import that connects the two modules.
