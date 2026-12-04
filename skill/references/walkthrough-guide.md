# Walkthrough guide

A walkthrough exists so the reader can predict what a function does on an
input they have not seen, without opening the file. Write for a competent
developer who has never seen this code.

## Which functions

- **standard**: the 3 to 7 functions a reader must understand to change this
  code safely. Pick by: entry points first, then functions holding the core
  logic or a decision, then anything with non-obvious edge cases. Skip thin
  wrappers, getters and glue.
- **deep**: every function you added or changed, most important first.

## The fields

| Field | Write | Avoid |
| ----- | ----- | ----- |
| Signature | Copied from disk, with types | Retyped or simplified |
| Purpose | One sentence: what problem it solves for its caller | Repeating the name ("validates the token") |
| Inputs / outputs | Each parameter and return value, with types, units, and what `None` or empty means | "Takes the data, returns the result" |
| Steps | 3 to 7 numbered steps in the order the code runs, each tied to line numbers | Narrating every line |
| Excerpt | The 5 to 25 lines that matter, copied from disk, with `<path>:<start>-<end>` | Whole files, code from memory, secrets |
| Edge cases | Concrete inputs and what happens: empty, missing, huge, malformed, concurrent | "Handles edge cases" |
| Called by / calls | Real callers and callees with paths, found by search | Guessed call sites |

Where a step exists because of a decision, cite it: "3. Skips paths in the
allowlist (D-003)".

## Annotating the excerpt

Annotate in the steps list, not inside the code: the excerpt must stay an
exact copy of what is on disk. Refer to lines by number ("line 42 returns
early when...").

If the function is too long to excerpt usefully, copy the core block and say
which lines were left out.

## Example

### `require_auth` · `src/auth/middleware.py:18-41`

- **Signature:** `def require_auth(request: Request, call_next: Callable) -> Response`
- **Purpose:** Rejects requests without a valid JWT before they reach any route, so new routes are protected without extra code (D-003).
- **Inputs / outputs:** `request`, the incoming request; `call_next`, the next handler. Returns the route's response, or a 401 response if the token is missing, expired or has a bad signature.
- **Steps:**
  1. Lines 20-21: if the path is in `PUBLIC_PATHS`, pass straight through (D-003).
  2. Lines 23-26: read the `Authorization` header; no header or no `Bearer ` prefix returns 401.
  3. Lines 28-33: decode with the key from `JWT_SECRET`; expired or bad signature returns 401.
  4. Lines 35-36: attach the user ID from the token to `request.state.user_id`.
  5. Line 38: call the route.
- **Excerpt:** the copied lines 20-38, fenced as `python`.
- **Edge cases:** `/login-admin` matches the prefix `/login` and is public (see Risks). A token with no `sub` claim raises `KeyError` and returns 500, not 401.
- **Called by / calls:** registered in `src/app.py:12`; calls `jwt.decode` and `call_next`.

Note what makes it useful: the steps give line numbers, each step that came
from a choice cites a decision ID, and the edge cases name inputs that a
reader would not guess.
