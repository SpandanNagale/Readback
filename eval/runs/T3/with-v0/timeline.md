# Timeline: Move unsupported-figure checking from keel/render.py into keel/figures.py, no behaviour change

`rb-20261204-1103-f97` · claude-code · started 2026-12-04T11:03:41+05:30

| Time | What |
| ---- | ---- |
| **2026-12-04** | |
| 11:03:41 | session start (startup) |
| 11:03:43 | prompt: “keel/render.py is too long. Move the unsupported-figure checking (the helpers from `_numbers_in` through `_unverified_figure_bullets`, with the constants they …” |
| 11:03:53 | read `keel/render.py` |
| 11:03:54 | read `keel/render.py` |
| 11:04:08 | shell `(readback start --task "Move unsupported-figure checking from keel/render.py into keel/figures.py, no behaviour change"…` → exit 0 |
| 11:04:14 | **D-001** decided: Re-import moved helpers into render's namespace → Import into render (live) |
| 11:04:14 | **D-002** decided: Move _slot_number_blob too → Move it (live) |
| 11:04:15 | shell `python -m readback decide --title "Re-import moved helpers into render's namespace" --context "render.py still calls _s…` → exit 0 |
| 11:04:18 | shell `{ printf '%s\n' '"""Unsupported-figure checking: every number in the rendered document must trace to an answer."""' 'fr…` → exit 0 |
| 11:04:29 | shell `sed -i 's/^from keel import engine, llm$/from keel import engine, llm\nfrom keel.figures import ( # noqa: F401 (_number…` → exit 0 |
