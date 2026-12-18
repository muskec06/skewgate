# 01 — Net items built once per board in every check

**Goal:** No check or T3 selection rebuilds the whole board's net items per net (the cause of the slow t2.via_stub fixed in phase-17/03).

**To do**
- t2.return_via (`via_stubs(board, net)` per net) and skewgate/sim/select.py (via_stub sections) pass shared `net_items(board)` and `StackupDelays(board)`.
- grep skewgate/ for other per-net calls of `net_items(board)` / `StackupDelays(board)` inside loops; fix the same way.
- Findings byte-identical before/after on all four boards at tier 3 (field-solve sections included); rerun scripts/runtimes.py.

**Done when:** identical findings; runtimes.json rerun; pushed.

**Out of scope:** new checks; kicad-cli speed.
