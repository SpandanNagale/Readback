# Decision guide

A decision entry exists so that, weeks later, someone can answer "why is it
this way?" in under a minute, and trust the answer because it was written
when the choice was made, not afterwards.

## When to log

Log **before** you write the code that carries out the choice, whenever you:

1. **Choose between real approaches**: two or more libraries, algorithms, data
   structures or designs that would each have worked.
2. **Change a contract**: a public interface, function signature, API route,
   schema, config key, CLI flag or dependency.
3. **Deviate**: from what the user asked for, or from an existing pattern in
   the repo.
4. **Skip, stub or defer**: leave out a case, mock something, or postpone work.
5. **Make a hard-to-reverse choice**: data migrations, deletions, renamed
   public things, anything other code or people will build on.

Quick test: *if a reviewer asked "why this way?", would the answer be more
than "there was no other sensible way"?* If yes, log it.

Do **not** log steps with no real alternative: fixing a typo, renaming a local
variable, running tests, reading files. Those are events.

## Schema

Record each decision with one call. The CLI stamps `id`, `ts` and `session`,
checks the fields, redacts secrets, and appends one line to
`decisions.jsonl`. It prints the new ID.

```bash
readback decide   --title "Cache embeddings in SQLite, not Redis"   --context "Re-embedding 4k docs on every run takes ~90 s; single-user CLI, no server"   --option "Redis: fast, but adds a service the user must install and run"   --option "SQLite file: stdlib, one file next to the data, slower for concurrent writers"   --choice "SQLite file"   --reason "Single user means no concurrent writers, and the CLI must not require a running service"   --confidence high --reversible easy   --file src/cache.py --file src/embed.py
# prints: D-002
```

Each `--option` is `"Name: trade-off"`, split at the first `": "`; `--choice`
must equal one option's name. Add `--reconstructed` for an entry written at
report time, and `--supersedes D-###` to replace an earlier one. The line it
writes:

```json
{"v": 1, "id": "D-002", "ts": "2026-12-03T14:12:40+05:30", "session": "rb-20261203-1412-q7m", "title": "Cache embeddings in SQLite, not Redis", "context": "...", "options": [{"name": "Redis", "tradeoff": "..."}, {"name": "SQLite file", "tradeoff": "..."}], "choice": "SQLite file", "reason": "...", "confidence": "high", "reversible": "easy", "files": ["src/cache.py", "src/embed.py"], "logged": "live"}
```

| Field | Rule |
| ----- | ---- |
| `id` | `D-001` upward within the session; assigned by the CLI |
| `ts` | Time of the decision, stamped by the CLI when you call it; so call it when you decide, not later |
| `logged` | `live` if written before the code; `--reconstructed` if added at report time |
| `title` | States the choice, not the topic ("Use SQLite for the cache", not "Cache") |
| `context` | What made this a decision: constraints, numbers, existing code |
| `options` | At least two, including the chosen one, each with a real trade-off |
| `choice` | Matches one option name exactly |
| `reason` | Specific to this repo and task; would not fit a different project unchanged |
| `confidence` | `low` when you are guessing; say so rather than sound sure |
| `reversible` | `easy`: revert one commit. `moderate`: touches callers or config. `hard`: data, public API, or other people depend on it |
| `files` | Paths this decision touches, as known at the time |

Append-only: never edit `decisions.jsonl`. To change your mind, log a new
decision with `--supersedes D-###` and a context that explains what changed.

The examples below are shown as readable blocks for brevity; record each one
with `readback decide` as above.

## Good examples

### Good 1: choosing between approaches

```markdown
## D-002 · Cache embeddings in SQLite, not Redis
- ts: 2026-12-03T14:12:40+05:30
- logged: live
- context: Re-embedding 4k docs on every run takes ~90 s; app is a single-user CLI with no server
- options:
  - Redis: fast, but adds a service the user must install and run
  - SQLite file: stdlib, one file next to the data, slower for concurrent writers
  - Pickle file: simplest, but whole file rewritten on each update and unsafe to load if tampered with
- choice: SQLite file
- reason: Single user means no concurrent writers, and the CLI must not require a running service
- confidence: high
- reversible: easy
- files: src/cache.py, src/embed.py
```

Why it is good: the context has numbers, every option has a real trade-off,
and the reason ties directly to facts in the context.

### Good 2: deviating from the request

```markdown
## D-004 · Return 422 instead of the requested 400 for bad payloads
- ts: 2026-12-03T15:03:11+05:30
- logged: live
- context: User asked for 400 on invalid input; every other route in api/ already returns 422 via the framework validator
- options:
  - 400 as requested: matches the request, but this route would behave differently from the other 14
  - 422 like the rest: consistent, but not what the user literally asked for
- choice: 422 like the rest
- reason: Clients already handle 422 from every other route; one 400 route would need special-casing
- confidence: medium
- reversible: easy
- files: api/orders.py
```

Why it is good: the deviation is out in the open, `medium` confidence admits
the user may disagree, and it is easy to reverse if they do.

### Good 3: deferring something

```markdown
## D-006 · Skip retry logic for the payments webhook
- ts: 2026-12-03T16:40:05+05:30
- logged: live
- context: Task is to parse webhook events; the provider already retries failed deliveries for 3 days
- options:
  - Add our own retry queue: covers our own downstream failures, adds a table and a worker
  - Rely on provider retries: no new code, but our handler must be idempotent
- choice: Rely on provider retries
- reason: Provider retries cover delivery failures; idempotency via the event ID is a 5-line check
- confidence: medium
- reversible: moderate
- files: webhooks/payments.py
```

Why it is good: the thing not built is visible, so the debrief can list it
under "Not done", and the reason states the condition it depends on.

## Bad examples

### Bad 1: no real alternatives

```markdown
## D-001 · Use Python
- context: Writing the script
- options:
  - Python: it is Python
- choice: Python
- reason: The repo is Python
```

What is wrong: there was never a choice. Only one option, the trade-off says
nothing. This is not a decision; do not log it.

### Bad 2: generic reason

```markdown
## D-003 · Use a dictionary for lookups
- context: Need to look up users
- options:
  - Dictionary: fast
  - List: slow
- choice: Dictionary
- reason: Better performance and best practice
```

What is wrong: "best practice" and "better performance" would fit any project.
No sizes, no access pattern, no link to this code. Fix: state how many users,
how often lookups happen, and what the key is.

### Bad 3: reconstructed but labelled live

```markdown
## D-005 · Use global middleware for auth
- ts: 2026-12-03T19:47:02+05:30
- logged: live
- context: 12 routes need auth
- options:
  - Per-route decorator: explicit
  - Global middleware: one place
- choice: Global middleware
- reason: Protects new routes by default
```

Written at report time after the middleware was already built, without
`--reconstructed`, so it reads as live. The content is fine; the label is
false, and a false label destroys trust in every other entry. Fix: pass
`--reconstructed`.
