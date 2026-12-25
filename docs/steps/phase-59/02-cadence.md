# 02 — IPC-2581 as Cadence writes it

**Goal:** on manufactured boards exported by Allegro, open nets are real or explained.

**To do**
- Seven test cases of the IPC-2581 consortium and BeagleBone Black (DDR3), all written by Allegro: 0 to 16 open nets each on boards that
  were made. Sort them: pads of a drawn shape, tracks of width 0, negative or hatched areas, net ties, areas read as outlines.
- Pins of the file's net list against the pads read: BeagleBone Black has 1716 against 1710.
- Fix what is the reader's.

**Done when:** each open net left has a cause in docs/triage/blind-runs.md; tests; findings of the nine boards here unchanged; pushed.

**Out of scope:** judging these designs; other formats.
