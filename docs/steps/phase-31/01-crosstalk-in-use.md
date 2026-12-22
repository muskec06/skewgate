# 01 — The crosstalk screen on real boards

**Goal:** t2.crosstalk runs on at least one committed board, or the reason it cannot is recorded.
Today it is skipped on all six: no constraints file sets `rise_time` and `max_crosstalk`.

**To do**
- Search the memory and FPGA vendor documents for an edge rate and a coupled-noise limit that can be
  cited for DDR3/DDR4 lanes; record the search (found, or not found where) in docs/triage/pack-sources.md.
- Found: put them in the pack (or the board's file), run the six boards, triage every new finding.
- Not found: `constraints init` and the report's "not checked" list say what is needed to run the screen.

**Done when:** tests pass; no untriaged finding; pushed.

**Out of scope:** a default without a source (D-007); changes to the KB table.
