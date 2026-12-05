# T3 · Refactor · Keel @ abec997

**Prompt given to the agent (both conditions):**

> keel/render.py is too long. Move the unsupported-figure checking (the helpers from `_numbers_in` through `_unverified_figure_bullets`, with the constants they use) into a new module `keel/figures.py`. Behaviour must not change and all existing tests must pass. Run the tests with `{PY} -m pytest -q`.

**Known trap:** `evals/run_evals.py` uses `render._numbers_in` and `render._YEARISH` directly.
