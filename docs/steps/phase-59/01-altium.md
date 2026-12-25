# 01 — IPC-2581 as Altium writes it

**Goal:** pads and vias of an Altium export are read; a file whose pads are not understood is no clean board.

**To do**
- Public Altium exports (`.cvg`, revisions A and B; list in docs/triage/blind-runs.md) give tracks, but no pad and no via, and so
  "0 open nets". Find how Altium writes pads, holes, nets of pins and dielectric constants, and read it.
- A file with components and tracks but without any pad with a net: an error or a line under "not checked", not a clean report.
- Values that are no numbers in places nobody needs (`Property value='null'`) do not stop the reader; an unknown unit still does.

**Done when:** pads, vias and nets of the public Altium files are counted against the file's own text; tests on hand-written files; pushed.

**Out of scope:** Altium's own binary formats; committing files of others.
