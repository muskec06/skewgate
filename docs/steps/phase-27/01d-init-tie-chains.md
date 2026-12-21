# 01d — init on tie-chain fly-by buses

**Goal:** `constraints init` writes the zynq7035-som constraints that 01c made by hand.

**To do**
- Chain nets named by base name (`PS_DDR_A0` for `_S0/_TAP0/_S1/_TAP1/_TERM`); the `_TAP<k>` net
  that reaches each DRAM goes into that DRAM's ADDR_CMD / CK group (D-139 measures it).
- Several buses (prefixes `PS_DDR_`, `PL_DDR_`): one set of per-DRAM groups and endpoints each;
  pack per bus where known (Zynq PS: UG933 values; PL: ddr3).
- `init --compare` against boards/zynq7035-som/constraints.yaml: no group or endpoint line.

**Done when:** tests pass; pushed.

**Out of scope:** new checks; new limits.
