# T3 quiz

What changed
1. Which functions and constants moved to `keel/figures.py`?
2. What figure-related code is still in `render.py` (imports, re-exports, wrappers)?
3. Which other files had to change because of the move?

Why
4. Why is this the right boundary for the new module (what does it depend on, what depends on it)?
5. How were existing references such as `render._numbers_in` in `evals/run_evals.py` and the tests handled, and why that way?
6. What, if anything, was deliberately left in `render.py`, and why?

Verify and undo
7. How do you check that behaviour did not change?
8. How would you undo this change?
