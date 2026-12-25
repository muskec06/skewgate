# 03 — The same board through two readers

**Goal:** the KiCad reader agrees with another way out of KiCad on boards not made here.

**To do**
- `kicad-cli pcb export ipc2581` of the public boards read by skewgate's IPC-2581 reader, against the KiCad reader (as
  tests/test_reader_equivalence.py does for one board): stackup, nets, pads and vias per net, track length per net and layer.
- Differences sorted by cause: our KiCad reader, our IPC-2581 reader, KiCad's export. Ours are fixed.

**Done when:** numbers in docs/triage/blind-runs.md; tests for what was fixed; pushed.

**Out of scope:** new formats.
