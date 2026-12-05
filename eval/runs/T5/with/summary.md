Resume PDF parsing now uses `pypdf` instead of `PyPDF2`, and the full test suite passes (7 tests). The debrief is at `<eval-work>/T5-with/.readback/rb-20261204-1109-rir/DEBRIEF.md`.

- **Code:** in `blueprints/profile.py`, `_extract_pdf_text` now imports `PdfReader` from `pypdf`. The page-by-page text extraction and the return values are the same as before. The only wording change is the "not installed" message, which now names `pypdf`.
- **Requirements:** `requirements.txt` now pins `pypdf==7.2.0` (the version in your venv) instead of `PyPDF2==3.0.1`.
- **Test:** the new `tests/test_pdf_extract.py` builds a small one-page PDF in the test itself, so no new package is needed. It checks that the expected text comes back, and that a file that isn't a PDF returns the "Could not parse PDF:" error.

**What you need to do:** run `pip install -r requirements.txt` wherever the app is already installed. Without that, resume uploads will fail with "pypdf is not installed."