The figure-checking code is now in its own module, `keel/figures.py`, and `keel/render.py` drops from about 1,180 lines to 1,012. All 272 tests pass with the command you gave.

- **What moved:** everything from `_numbers_in` through `_unverified_figure_bullets`, plus the constants they use (`_NUM_RE`, `_THRESHOLD_RE`, `_FIGURE_RE`, `_YEARISH`, `_COMPARATOR_BEFORE`, `_QUANTITY_AFTER`). The code was copied without any edits.
- **How `render.py` still finds them:** it imports back the five names it needs. That includes `_numbers_in` and `_YEARISH`, which `evals/run_evals.py` reaches as `render._numbers_in` and `render._YEARISH`, so the evals file didn't need any changes.

One thing to know: if any code swaps out a helper like `render._num_val` (for example in a test), the swap would no longer affect anything, because `figures.py` uses its own copy. Nothing in the repo does this today.

I also wrote a short record of the change and the reasoning behind it to `<eval-work>/T3-with/.readback/rb-20261204-1106-5kb/DEBRIEF.md`.