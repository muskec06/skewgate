# 03 — Branch delay per rank on shared nets

**Goal:** on nets that run to both ranks (address, BA, RAS/CAS/WE), the delay to each DRAM is
reported, so a reviewer sees branch imbalance.

**To do**
- A measurement (finding with severity info, or a report table) of delay FPGA to each DRAM for
  nets with pads on both, and the difference between branches; a limit only where a cited
  vendor value exists (otherwise "no limit" in the report, not a made-up value).
- Units ps; deterministic order; source of the method in methods/.
- Tests on a fixture with a T-split and on butterstick (values listed in the handoff note).

**Done when:** tests pass; pushed.

**Out of scope:** fly-by write-leveling models; T3 for branches.
