# Example: a real readback session

Task T1 from the [evaluation](../../eval/results.md): a bug fix in a Flask app, run by headless Claude Code (`claude-opus-5-5`) with readback installed. Every file here is what the session left on disk; only local paths were replaced with `<eval-work>` and `<home>`.

Read in this order:

1. [`DEBRIEF.md`](DEBRIEF.md): the report.
2. [`decisions.jsonl`](decisions.jsonl): the decisions behind it, with timestamps showing they were logged before the edits.
3. [`timeline.md`](timeline.md): everything in time order.
4. [`agent-final-reply.md`](agent-final-reply.md): the agent's own short reply.

For comparison, the same task run without readback ended with only this reply: [`eval/runs/T1/without/summary.md`](../../eval/runs/T1/without/summary.md).
