# 01 — IPC-2581 files as fast as KiCad files

**Goal:** tier 1 on an IPC-2581 file keeps the 10 s that hold for KiCad files.

**To do**
- BeagleBone Black (1710 pads, 854 vias) takes about 10 s to load, a board of 8000 pads 25 s. Measure where the time goes (parsing, areas,
  cut-outs, joining) and shorten it; the board model must stay the same, field by field.
- The cache of loaded boards, if there is one for KiCad files, also for .xml.

**Done when:** tier 1 on BeagleBone Black under 10 s; the model equal before and after on the public files; numbers in
docs/triage/blind-runs.md; pushed.

**Out of scope:** a new dependency for parsing.
