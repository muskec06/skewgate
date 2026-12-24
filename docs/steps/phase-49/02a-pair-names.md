# 02a — Pair names as KiCad has them

**Goal:** `DQS_P0`/`DQS_N0` and `DQS0P`/`DQS0N` are pairs like `DQS0_P`/`DQS0_N` (docs/triage/blind-runs.md, problem 1).

**To do**
- constraints/pairs.py takes P/N with and without `_`, and with a number after it; all packs' strobe and clock patterns too.
- A net is one side of a pair only when the other side exists.

**Done when:** tests; init output of the boards here unchanged; scalingRF gets 4 of 4 strobes; pushed.

**Out of scope:** bus names (02b).
