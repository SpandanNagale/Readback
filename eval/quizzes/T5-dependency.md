# T5 quiz

What changed
1. Which files changed for the migration?
2. What changed in the import and error handling of `_extract_pdf_text`?
3. What changed in requirements.txt?

Why
4. Why pypdf, rather than keeping PyPDF2 or using another library?
5. Was the "not installed" / parse-error behaviour kept or changed, and why?
6. Did any API difference between PyPDF2 and pypdf matter here, and how was it handled?

Verify and undo
7. How does the new test get a PDF to parse, and what does it check?
8. How would you undo this change?
