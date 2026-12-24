# 03d — Faster tier 1

**Goal:** T1 keeps its 10 s budget on zynq7035-som with room to spare.

Found while running gate 49: gate 29 measured 10.8 to 11.1 s on that board. The code is not slower than in phase 48 (both 8.6 to
11 s in turns); the machine varies by more than the room that was left.

**To do**
- Work out the pads, joins, items and length graphs of a board once instead of per call.

**Done when:** own findings of the boards here unchanged; the time measured before and after in turns; pushed.

**Out of scope:** the budget itself; new checks.
