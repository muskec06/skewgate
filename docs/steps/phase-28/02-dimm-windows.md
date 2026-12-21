# 02 — DIMM interface windows

**Goal:** a board that routes to a DIMM slot is judged with the vendor's DIMM rules, not the
component ones (data-center-dram-tester today: component CK-to-DQS window, D-142).

**To do**
- Read UG583 v1.29 DIMM tables (Table 43 DDR4 DIMM, Table 40 DDR3 DIMM) and UG586 (RDIMM
  450-750 ps) verbatim in the scratchpad; record them in docs/triage/pack-sources.md.
- A board-level choice of topology (e.g. `topology: dimm` per include, decided in the step and
  recorded in DECISIONS) that swaps the cited windows; init writes it when an endpoint is a DIMM
  socket (footprint or value says DIMM).
- Re-triage data-center-dram-tester's clock-lag findings under the DIMM window.

**Done when:** data-center-dram-tester is judged with the DIMM window; every finding triaged; pushed.

**Out of scope:** rules for the DIMM module's own PCB; write-leveling timing models.
