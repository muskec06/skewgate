# 03 — `skewgate watch` prints what changed

**Goal:** While editing in KiCad, each save shows only the findings that are new or gone since the last save.

**To do**
- skewgate watch keeps the previous Report in memory and prints `skewgate diff` lines after each run (full summary on the first run, `--full` to keep printing it).
- Tests with a fake file change sequence (BoardBuilder writes): new, gone, unchanged.

**Done when:** tests pass; docs/workflows.md watch paragraph updated; pushed.

**Out of scope:** desktop notifications; KiCad plugin (D-013).
