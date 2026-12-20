# 02 — init writes per-rank endpoints

**Goal:** `constraints init` on a two-rank board measures each rank to its own DRAM.

**To do**
- init: when a second DRAM footprint shares the lane nets and has its own CS<n>/CKE<n>/ODT<n>/CK<n>
  nets, write a rank-1 address/command group from the pack template and `endpoints` for it
  (FPGA to the second DRAM); a note names both DRAMs.
- `init --compare` on butterstick: the rank-1 ADDR_CMD line from phase 23 is gone.
- Tests: init on butterstick writes the rank-1 group and endpoints; one-rank boards unchanged.

**Done when:** tests pass; pushed.

**Out of scope:** T-branch measurement; ranks beyond two.
