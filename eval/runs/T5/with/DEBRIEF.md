# Debrief: Switch resume PDF parsing from deprecated PyPDF2 to pypdf, update requirements.txt, keep behaviour, add a test for PDF …

`rb-20261204-1109-rir` · depth: standard · 2026-12-04

<!-- Built by `readback report`. Facts and logged decisions are filled in; replace every `agent:` placeholder. Any sentence that says why cites a D-###; consequences of rejected options start with Estimate:. -->

## 1. TL;DR

- **Built:** Resume PDF parsing now imports `PdfReader` from `pypdf` instead of deprecated `PyPDF2`; `requirements.txt` pins `pypdf==7.2.0` (D-001). New `tests/test_pdf_extract.py` covers text extraction and the bad-file error path (D-002).
- **Status:** done; 7 tests pass.
- **Check first:** reinstall deps (`pip install -r requirements.txt`) wherever the app is deployed, since `PyPDF2` is no longer listed.

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / report built | 2026-12-04T11:09:51+05:30 / 2026-12-04T11:10:36+05:30 (1 min) |
| Base commit | `6bf30904a012` |
| Files touched | 3: 2 changed, 1 added, 0 deleted |
| Lines | +39 / −3 |
| Tests run | `<eval-work>/venv-pt…`: exit 0 |
| Decisions | 2 live, 0 reconstructed |
| Hook events | 1 prompts, 3 reads, 3 edits, 3 commands, 0 errors |
| Excluded (already modified before session) | `.gitignore` |

## 3. Change map

| File | Status | Lines | What changed | Why | Decisions |
| ---- | ------ | ----- | ------------ | --- | --------- |
| `blueprints/profile.py` | M | +2 −2 | `_extract_pdf_text` imports from `pypdf`; the ImportError message names `pypdf` | PyPDF2 is deprecated; pypdf has the same API, so behaviour is unchanged (D-001) | D-001 |
| `requirements.txt` | M | +1 −1 | `PyPDF2==3.0.1` → `pypdf==7.2.0` | Exact pin matching the venv (D-001) | D-001 |
| `tests/test_pdf_extract.py` | A | +36 −0 | Builds a one-page PDF in `tmp_path` and checks the extracted text; checks that a non-PDF returns the `Could not parse PDF:` error | No new dependency, and the expected text is visible in the test (D-002) | D-002 |

## 4. Flow diagram

```mermaid
flowchart LR
  U[POST /profile with resume] --> S[save to UPLOAD_FOLDER]
  S --> E[_extract_pdf_text]
  E --> R["pypdf.PdfReader (changed)"]
  R --> T[(text, None) or (None, error)]
  X["test_pdf_extract.py (new)"] --> E
```

## 5. Key function walkthroughs

`blueprints/profile.py:21-32` `_extract_pdf_text`: only the import line changed. It imports `PdfReader` lazily, joins each page's `extract_text()` with newlines, strips the result, and returns `(text, None)`, or `(None, message)` on a missing library or parse failure. pypdf keeps the same `PdfReader(path).pages[i].extract_text()` API as PyPDF2 3.x, so callers see the same behaviour (D-001).

`tests/test_pdf_extract.py` `_write_pdf`: writes a minimal PDF 1.4 file (catalog, pages, page, content stream, Helvetica font) with a correct xref table, so pypdf parses it without recovery warnings (D-002).

## 6. Decision records

### D-001 · Pin pypdf==7.2.0 in place of PyPDF2 (live)

- **Context:** PyPDF2 deprecated; pypdf is its successor with the same PdfReader/pages/extract_text API; venv has 7.2.0
- **Options considered:**
  - pypdf==7.2.0: matches installed venv, exact pin like rest of requirements.txt
  - pypdf>=4: looser range, unlike repo's exact-pin style
- **Choice:** pypdf==7.2.0
- **Reason:** Repo pins every dep exactly; pin what the venv actually tests against
- **Confidence / reversible:** high / easy
- **Files:** `requirements.txt`, `blueprints/profile.py`
- **With each alternative:**
  - pypdf>=4: Estimate: same code; picks up future releases automatically, but builds may differ from the tested venv.

### D-002 · Build test PDF as hand-written bytes in the test (live)

- **Context:** Need a PDF containing known text to test _extract_pdf_text; no PDF writer with text support installed
- **Options considered:**
  - Hand-written minimal PDF bytes: no new dependency, ~15 lines
  - Add reportlab/fpdf as test dep: readable, but new dependency for one test
  - Commit a binary fixture PDF: opaque, can't see what text it holds
- **Choice:** Hand-written minimal PDF bytes
- **Reason:** No new dependency and the expected text is visible in the test
- **Confidence / reversible:** high / easy
- **Files:** `tests/test_pdf_extract.py`
- **With each alternative:**
  - Add reportlab/fpdf as test dep: Estimate: about 5 lines instead of 20 for the PDF builder, at the cost of an extra pinned package.
  - Commit a binary fixture PDF: Estimate: shortest test, but the expected text is hidden inside a binary file.

## 7. Assumptions

- Changing the ImportError message from "PyPDF2 is not installed." to "pypdf is not installed." counts as keeping the behaviour, since the message now names the right package (`blueprints/profile.py:25`).

## 8. Not done and known gaps

None. A search for `PyPDF2` found no other references, including in docs. The SQLAlchemy `Query.get()` LegacyAPIWarning in `test_task_status_update` was already there and is out of scope.

## 9. Risks

| Risk | Where | Why it matters | Mitigation |
| ---- | ----- | -------------- | ---------- |
| Existing installs still have PyPDF2 and no pypdf | deployment envs | the upload would return "pypdf is not installed." | run `pip install -r requirements.txt` |

## 10. How to verify

Commands run this session:

- `<eval-work>/venv-pt/Scripts/python.exe -m pytest -q 2>&1` → exit 0

`venv-pt/Scripts/python.exe -m pytest -q` should report `7 passed`.

## 11. How to undo

```bash
git checkout 6bf30904a012 -- blueprints/profile.py requirements.txt
rm tests/test_pdf_extract.py   # files added this session
```

Side effects to reverse: None.

## 12. Reading order

1. `blueprints/profile.py:21-32`, the only code change.
2. `tests/test_pdf_extract.py`, the new test.
3. `requirements.txt`.
