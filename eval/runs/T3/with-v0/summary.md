The figure-checking code now lives in `keel/figures.py`. I moved it without changing it, and all 272 tests pass.

- **What moved:** everything from `_numbers_in` through `_unverified_figure_bullets`, plus the six regex constants they use. That includes `_slot_number_blob`, because it sits inside the range you named. `keel/render.py` went from 1,174 to 1,012 lines.
- **What to check:** `keel/render.py` now imports five names back from `keel.figures`. Three are still called inside `render.py`. The other two, `_numbers_in` and `_YEARISH`, are there only because `evals/run_evals.py` reads them as `render._numbers_in` and `render._YEARISH`. This way neither file had to change otherwise.
- **How I confirmed nothing changed:** I compared the removed lines with the new file, and blank lines are the only difference. Line endings are as they were.

The decision log's report wrongly says no tests were run, because the logging hooks missed the pytest run.

Your existing `.gitignore` change was left alone.

The full decision log and how to verify are in `<eval-work>/T3-with/.readback/rb-20261204-1103-f97/DEBRIEF.md`.