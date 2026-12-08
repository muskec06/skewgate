# 04 — Export/watch workflow docs

**Goal:** A user can run skewgate on every board save from KiCad or another ECAD tool.

**To do**
- `skewgate watch <file> --tier 1` (polls mtime, reruns, prints the summary); no new dependencies.
- docs/workflows.md: KiCad direct, IPC-2581 export from other tools, CI use; what each tier needs.

**Done when:** watch tested with a temp file; docs written; check clean; pushed.

**Out of scope:** ECAD plugins.
