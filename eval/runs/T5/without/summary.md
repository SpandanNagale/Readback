Resume PDF parsing now uses `pypdf` instead of PyPDF2, and all 7 tests pass (the 5 existing ones plus 2 new ones).

- **`blueprints/profile.py`**: `_extract_pdf_text` now imports `PdfReader` from `pypdf`. Nothing else in it changed; the only difference is the "not installed" error message now says `pypdf`.
- **`requirements.txt`**: replaced `PyPDF2==3.0.1` with `pypdf==7.2.0`, the version already installed in the venv.
- **`tests/test_pdf.py`** (new):
  - One test builds a small one-page PDF in code and checks that its text comes back out with no error.
  - One test feeds in a file that isn't a PDF and checks the "Could not parse PDF" error path.

The test PDF is built in code, so there's no sample file to keep in the repo and nothing new to install.

The one warning in the test output is older than this change: SQLAlchemy flags a deprecated `Query.get()` call during `test_task_status_update`.