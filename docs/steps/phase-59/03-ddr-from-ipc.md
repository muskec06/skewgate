# 03 — A DDR3 board from an IPC-2581 file, start to end

**Goal:** `constraints init` and `check` work on a board that never was a KiCad file.

**To do**
- BeagleBone Black (Allegro, DDR3): `constraints init` on the .xml, then `check` to tier 2. Compare the groups, lanes, planes and lengths
  with the net list and the names in the file. What init needs from pin functions, which the format lacks, comes from tables or is asked for.
- The page docs/workflows.md for other tools says what works and what to give by hand.

**Done when:** a run without hand edits gives groups that hold; numbers in docs/triage/blind-runs.md; tests; pushed.

**Out of scope:** packs for processors (the owner's decision); committing the board.
