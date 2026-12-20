# 02 — Per-device groups on a fly-by bus

**Goal:** address/command and CK are measured from the FPGA to each DRAM on the chain, not only to one.

**To do**
- Generalise the rank split of D-130: init finds N DRAMs on a shared address bus and writes
  `<name>_D<n>` groups with endpoints FPGA to DRAM n (pack template limits and source, as D-130).
- The flyby fixture's constraints from init; T1 findings per device; the seeded long stub shows.
- Tests: two-rank butterstick output unchanged; fixture gives one group per DRAM.

**Done when:** tests pass; pushed.

**Out of scope:** write-leveling limits; DIMM boards.
