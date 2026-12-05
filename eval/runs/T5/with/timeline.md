# Timeline: Switch resume PDF parsing from deprecated PyPDF2 to pypdf, update requirements.txt, keep behaviour, add a test for PDF …

`rb-20261204-1109-rir` · claude-code · started 2026-12-04T11:09:51+05:30

| Time | What |
| ---- | ---- |
| **2026-12-04** | |
| 11:09:51 | session start (startup) |
| 11:09:54 | prompt: “PyPDF2 is deprecated. Switch resume PDF parsing to its successor `pypdf` (already installed in the venv), update requirements.txt, keep the behaviour the same,…” |
| 11:10:00 | read `blueprints/profile.py` |
| 11:10:01 | read `requirements.txt` |
| 11:10:01 | read `tests/test_app.py` |
| 11:10:09 | shell `(readback start --task "Switch resume PDF parsing from deprecated PyPDF2 to pypdf, update requirements.txt, keep behavi…` → exit 0 |
| 11:10:17 | shell `python -m readback decide --title "Pin pypdf==7.2.0 in place of PyPDF2" --context "PyPDF2 deprecated; pypdf is its succ…` → exit 0 |
| 11:10:17 | **D-001** decided: Pin pypdf==7.2.0 in place of PyPDF2 → pypdf==7.2.0 (live) |
| 11:10:17 | **D-002** decided: Build test PDF as hand-written bytes in the test → Hand-written minimal PDF bytes (live) |
| 11:10:20 | edit `blueprints/profile.py` +2 −2 |
| 11:10:21 | edit `requirements.txt` +1 −1 |
| 11:10:27 | create `tests/test_pdf_extract.py` +36 −0 |
| 11:10:32 | test `<eval-work>/venv-pt/Scripts/python.exe -m pytest -q 2>&1` → exit 0 |
