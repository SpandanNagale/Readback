---
name: readback
description: Keeps an honest record of a coding session so the developer understands the code they ship. Logs each design decision with its reason and rejected options at the moment it is made, then writes DEBRIEF.md at the end. Use at the start of any task that will change code (feature, bug fix, refactor, new module, dependency or config change), and whenever the user asks for a readback, debrief, decision log, or an explanation of what was built and why. The user may pass a depth (/readback quick|standard|deep); when you load it yourself, pass no argument, which means standard. Do not use for questions or reviews that change no files.
---

# readback

Pay down comprehension debt from coding agents.

Your job in this skill is to leave behind a record that lets the developer
**explain, change and defend** your code without rereading the whole diff.
You do that in three steps: start a session, log decisions live while you
work, write DEBRIEF.md when the task is done.

The one rule everything else serves: **a reason is written down at the moment
the decision is made, never reconstructed at the end.** A confident, invented
"why" is worse than no "why" at all.

## 1. Start the session

Do this before your first edit, not after. All logging goes through the
`readback` command (install: `pip install -e <readback repo>`). If `readback`
is not on PATH, use `python -m readback` instead; if neither works, tell the
user readback is not installed and carry on without logging.

```bash
readback start --task "<the user's request in one line, in their words>"   --depth standard --model <your model ID>
```

It finds the git root, opens `<root>/.readback/<session-id>/` (or claims the
one a SessionStart hook just opened), records the base commit and the files
already modified before you started (`already_dirty`: not yours, never claim
them), and adds `.readback/` to `.gitignore`. It prints the session folder;
if it says it added the `.gitignore` line, mention that in your first reply.
DEBRIEF.md goes in that folder, so it is ignored too; the user can copy it out
to commit it.

Depth is the user's choice, never yours. Use the depth from the argument
(`/readback quick|standard|deep`); with none given, use `standard`, even for a
one-line fix. If the user asks for a different depth mid-session, use that
depth for the report; it never changes the live logging.

## 2. Log decisions live

### When you must log

Log a decision **before** you write the code that carries it out, whenever you:

- choose between two or more real approaches, libraries or data structures;
- change a public interface, schema, config or dependency;
- deviate from the user's request or from an existing pattern in the repo;
- skip, stub or defer something;
- make any choice that would be hard to reverse.

**One call per decision, at the moment you make it.** The CLI stamps the
time when you call it, so a call made later records a later time. Do not
collect several decisions and log them together: the log keeps the order of
your thinking. A scratch prototype that settles a choice counts as the moment;
log it before you move on to the next choice.

If you are unsure whether something counts, log it. A short entry costs little;
a missing one is the failure this skill exists to prevent. See
`references/decision-guide.md` for good and bad examples.

Do **not** log routine steps with no real alternative (renaming a local
variable, fixing a typo, running tests). Those are events, not decisions.

### Format

```bash
readback decide   --title "Use JWT middleware instead of per-route checks"   --context "12 routes need auth; existing code checks tokens inline"   --option "Per-route decorator: explicit, but easy to forget on new routes"   --option "Global middleware: one place, needs an allowlist for public routes"   --choice "Global middleware"   --reason "New routes are protected by default"   --confidence high --reversible easy --file src/auth/middleware.py
# prints: D-003
```

- Each `--option` is `"Name: trade-off"`; give at least two, including the one
  chosen. If there truly was only one option, it is not a decision.
- `--choice` must equal one option's name exactly.
- `--confidence`: `high`, `medium` or `low`. Use `low` when you are guessing;
  that is useful information, not a weakness.
- `--reversible`: `easy`, `moderate` or `hard`.
- `--file`: each path this decision touches, as known at the time.

The CLI assigns the ID and timestamp and appends one line to
`decisions.jsonl`. **The log is append-only.** Never edit that file. If you
change your mind, log a new decision with `--supersedes D-002` and a context
that says what changed.

### Notes

Log anything else worth knowing as it happens, one call each:

```bash
readback note assumption "Public routes are only /health and /login" --file src/auth/middleware.py
readback note deferred "Token refresh not implemented; out of scope for this task"
readback note question "Should expired tokens return 401 or 403?"
readback note risk "Allowlist is matched by prefix; /login-admin would be public"
```

Tags: `assumption` (something you guessed instead of asking), `deferred`
(work you chose not to do), `question` (open for the user), `risk`
(security, performance, fragility, new dependency).

### What hooks record for you

If the readback hooks are installed, every prompt, file read, edit, command
and its exit code lands in `events.jsonl` automatically. Do not log those
yourself; log only the *why*. Without hooks, the report still works from git.

### What never goes in the logs

- **No file contents.** Refer to code by path, function name and line count.
- **No secrets.** Never write API keys, tokens, passwords, connection strings,
  private keys or `.env` values, even partially. Name them instead
  ("the `STRIPE_KEY` env var"). The CLI redacts known key formats, but a
  bare hex key or a password with no name next to it can slip through, so
  this stays on you.
- **No long command output.** Summarise: command, exit code, one line of result.

## 3. Write DEBRIEF.md

Do this when the task is done, before your final reply. If you stop early
(blocked, out of scope, user interrupted), still write it and say so in the
TL;DR.

### Reconcile before building

1. For every file you changed, check that a decision covers why it changed.
   If a meaningful reason exists that was never logged, log it now with
   `readback decide --reconstructed`. Do not hide the gap.
2. Do not fill gaps you cannot honestly explain. If you do not know why
   something was done (for example, it was in `already_dirty`), say so.
3. Look for docs your change made stale. Search the README, CLAUDE.md or
   AGENTS.md, other docs, and docstrings of the changed modules for text that
   describes the behaviour you changed (names of changed functions, files,
   flags, and phrases from limitations or known issues). Fix each stale line
   if it is in scope; otherwise list it under section 8 with its path and
   line.

### Build the scaffold

```bash
readback report            # uses the session's depth; pass --depth only if the user asked for another
```

It writes `timeline.md` and `DEBRIEF.md` in the session folder, with every
fact already filled in from `session.json`, the logs and git: session facts,
one change-map row per changed file (status, line counts, linked decision
IDs), every decision record with its options and label, your notes, the test
commands that ran with their exit codes, and the undo commands. Files in
`already_dirty` and `.readback/` are left out. It includes only the sections
your depth calls for:

| Depth | Sections | Use it for |
| ----- | -------- | --------- |
| quick | 1, 2, 3, 8, 10 | Small fixes, typo-level changes |
| standard (default) | 1 to 12 | Normal features and refactors |
| deep | All 14, plus walkthroughs of every changed function | Big features, unfamiliar code, learning, interview prep |

If you log another decision afterwards, rebuild with `readback report --force`
before filling anything (it overwrites DEBRIEF.md).

### Fill the placeholders

Replace every `<!-- agent: ... -->` comment in DEBRIEF.md with your text:
TL;DR, what and why per change-map row, one `Estimate:` per rejected option,
flow diagram, walkthroughs, assumptions, gaps, risks, verify and undo
details, reading order (and glossary and quiz at deep). Write "None." where a
section has nothing to say. `references/report-template.md` shows the shape
of each section; `references/walkthrough-guide.md` how to explain a function.

- Do not change the facts the script wrote. If one looks wrong, say so in
  section 8 rather than editing it.
- "Decisions: none logged" on a change-map row means no logged decision
  names that file; cite one that covers it, or log a reconstructed one and
  rebuild.
- Tests: only report tests that actually ran. The scaffold lists them; do not
  add results you did not see.
- When done, no `<!-- agent:` placeholder may remain: the Stop hook keeps
  reminding you while one does.

### Rules the report must follow

1. **Every reason links to a decision ID.** Any sentence that says why
   something was done cites `D-###`. No ID, no reason.
2. **Every decision shows its label.** Write `(live)` or `(reconstructed)`
   next to each decision ID in section 6. Never relabel a reconstructed
   decision as live.
3. **Alternatives' consequences are estimates.** When you describe what would
   have changed with a rejected option, mark it `Estimate:`. You did not build
   that option, so you do not know.
4. **Decision records are complete.** Every record in section 6, however
   small, repeats every option from its log entry and gives one `Estimate:`
   line per rejected option. Do not shorten later records to save space; cut
   other sections first.
5. **Code excerpts are copied from disk.** Read the file and copy the lines
   exactly, with the path and line range. Never retype code from memory. Leave
   out any line containing a secret.
6. **TL;DR comes first** so a quick reader can stop there.
7. **Facts come from the scaffold.** Line counts, file lists and test
   results come from `readback report` (or, if it is unavailable, from
   `git diff --numstat <base_commit>`, `git status --porcelain` and the
   logs), never from recollection.

### Hand it over

Your final reply is short and contains only:

1. the path to DEBRIEF.md;
2. the TL;DR, pasted as written;
3. anything the user must act on (open questions, stale docs you did not
   fix, failing tests), one line each.

Do not write a separate summary of the work before or after it: the TL;DR is
the summary, and the rest is in DEBRIEF.md.
