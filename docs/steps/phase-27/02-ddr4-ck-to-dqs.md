# 02 — CK-to-DQS for the DDR4 pack

**Goal:** the ddr4 pack's DQS pairs carry the CK-to-DQS window where a vendor document gives one
(D-135 did this for ddr3 from UG586 p. 178).

**To do**
- Read Xilinx UG583 (DDR4 PCB guidelines, trace length section) in the scratchpad; quote the CK to
  DQS rule verbatim. If a window is given: `clock` + `min_clock_lag`/`max_clock_lag` on the ddr4
  pack's DQS pair template with document, revision and section. If not: `clock` only (note "no
  limit"), and record the search in docs/triage/pack-sources.md.
- Check the DDR4 boards (findings must be triaged or none appear); tests for the pack.

**Done when:** tests pass; pushed.

**Out of scope:** RDIMM/UDIMM module rules; timing models of write leveling.
