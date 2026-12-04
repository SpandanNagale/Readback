# DEBRIEF.md template

`readback report` builds DEBRIEF.md for you with the facts filled in and
`<!-- agent: -->` placeholders for the rest; use this file as the guide to
what each section should look like when filled. If `readback report` is
unavailable, copy everything below the line into `DEBRIEF.md` instead, keep
only the sections your depth level includes (shown in each heading's comment),
keep their numbers so readers can tell what was left out, and delete every
`<!-- -->` comment once the section is filled.

Rules that apply to every section:

- Any sentence that says *why* cites a decision ID, like `(D-003)`.
- Numbers, file lists and test results come from commands, never from memory.
- Code excerpts are copied from disk with path and line range.
- Consequences of options you did not build start with `Estimate:`.
- If a section has nothing to say, write "None." Do not drop it silently.

---

# Debrief: <task in one line>

`<session-id>` · depth: <quick|standard|deep> · <date>

## 1. TL;DR

<!-- quick, standard, deep. Five lines max: what was built, whether it is done, the one thing to check first. -->

- **Built:**
- **Status:** <done | partly done | blocked>: <one clause>
- **Check first:**

## 2. Session facts

<!-- quick, standard, deep. Every value from git or your logs; write "unknown" rather than guess. -->

| Fact | Value |
| ---- | ----- |
| Agent / model | |
| Started / ended | |
| Base commit | |
| Files touched | <n changed, n added, n deleted> |
| Lines | +<added> / -<removed> |
| Tests run | <command: result, or "no tests run"> |
| Decisions | <n live, n reconstructed> |
| Excluded (already modified before session) | |

## 3. Change map

<!-- quick, standard, deep. One row per changed file from git diff; "why" cites decision IDs. -->

| File | What changed | Why | Decisions |
| ---- | ------------ | --- | --------- |
| | | | |

## 4. Flow diagram

<!-- standard, deep. A Mermaid diagram of how data and calls move through the new or changed code; mark new nodes. -->

```mermaid
flowchart LR
    A[Caller] --> B[New or changed function]
```

## 5. Key function walkthroughs

<!-- standard: the 3 to 7 most important functions; deep: every changed function. Follow references/walkthrough-guide.md. -->

### `<function_name>` · `<path>:<start>-<end>`

- **Signature:**
- **Purpose:**
- **Inputs / outputs:**
- **Steps:**
  1.
- **Excerpt** (copied from disk):

  ```<language>
  ```

- **Edge cases:**
- **Called by / calls:**

## 6. Decision records

<!-- standard, deep. One block per entry in decisions.jsonl, in ID order, with its live or reconstructed label. Every record keeps all its options and one Estimate: line per rejected option; never shorten later records. -->

### D-001 · <title> (live)

- **Context:**
- **Options considered:**
  - <option>: <trade-off>
- **Choice:**
- **Reason:**
- **Confidence / reversible:**
- **With each alternative:**
  - <option>: Estimate: <speed, complexity, dependencies, what breaks or gets easier>

## 7. Assumptions

<!-- standard, deep. Every `assumption` note from notes.jsonl, plus anything you guessed instead of asking; say where it lives in the code. -->

- <assumption> · <path>

## 8. Not done and known gaps

<!-- quick, standard, deep. Unfinished work, TODOs you added, skipped or failing tests, `deferred` and `question` notes, and stale docs you did not fix (path:line). -->

- 

## 9. Risks

<!-- standard, deep. Security, performance, fragile code, new dependencies; `risk` notes; say how likely and how bad. -->

| Risk | Where | Why it matters | Mitigation |
| ---- | ----- | -------------- | ---------- |
| | | | |

## 10. How to verify

<!-- quick, standard, deep. Exact commands to run and what correct output looks like; say which ones you ran yourself. -->

```bash
```

Expected:

## 11. How to undo

<!-- standard, deep. Files or commits to revert, plus migrations, config, installs or other side effects to reverse. -->

```bash
git checkout <base_commit> -- <paths>
```

Side effects to reverse:

## 12. Reading order

<!-- standard, deep. Which files to read first and why, so a newcomer builds the right mental model fastest. -->

1. `<path>`: <why first>

## 13. Glossary

<!-- deep. New terms, libraries or patterns introduced in this session, one line each. -->

- **<term>:**

## 14. Check your understanding

<!-- deep. 3 to 5 questions on what changed, why, and how to verify; answers cite decision IDs or paths. -->

1. 
2. 
3. 

<details>
<summary>Answers</summary>

1. 
2. 
3. 

</details>
