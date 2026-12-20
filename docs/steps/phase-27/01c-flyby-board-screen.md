# 01c — Screen and triage the public fly-by board

**Goal:** zynq7035-som is screened per DRAM and every finding has a verdict.

**To do**
- `constraints init` names chain nets by their base name (`PS_DDR_A0` for `PS_DDR_A0_S0...`),
  handles both buses (PS_, PL_) and writes per-DRAM groups and endpoints (D-134); boards/
  zynq7035-som/constraints.yaml from init, hand edits recorded.
- T2 run; docs/triage/zynq7035-som.md/.yaml: every finding true/false/undecided with a reason
  (package delay not included: say so, like D-096).

**Done when:** every finding triaged; tests pass; pushed.

**Out of scope:** new checks; a Zynq family pack (PS DDR pins).
