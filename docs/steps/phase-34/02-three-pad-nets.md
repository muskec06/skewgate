# 02 — Crosstalk on nets with three pads

**Goal:** t2.crosstalk adds up noise along one path, not over every branch of the net.
Today a net with three pads (butterstick DQ, two ranks) counts the pieces of both branches as if in one place.

**To do**
- Take the pieces along the pad-to-pad path of the group's endpoints (board/length.py `runs`); without endpoints the
  path with the largest sum. The tier-3 solve uses the same pieces.
- Hand-calculated test with a branch; repeat the trial on butterstick (docs/triage/pack-sources.md, D-160, D-161).

**Done when:** tests pass; screen at or above the solve on every trial net; trial table updated; pushed.

**Out of scope:** a noise limit without a source (D-158).
