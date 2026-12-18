# 02 — Compare a skeleton with a hand-written file

**Goal:** a reviewer sees in a few lines how a hand-written constraints.yaml differs from what the board alone suggests.

**To do**
- `skewgate constraints init BOARD --compare constraints.yaml`: prints groups, layers and endpoints only in the skeleton, only in the file, and with different values (deterministic order); writes nothing; exit 0 when equal, 1 when different.
- Tests on the four boards (artix and DDR4 must report no group differences).
- docs/constraints.md: usage and one example output.

**Done when:** tests pass; pushed.

**Out of scope:** merging or rewriting the user's file.
