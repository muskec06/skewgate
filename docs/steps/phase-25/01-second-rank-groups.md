# 01 — Second-rank groups on butterstick

**Goal:** butterstick's second DRAM (U12, rank 1) is measured, not only listed as "not measured".

**To do**
- boards/butterstick/constraints.yaml: rank-1 address/command group (CS1, CKE1, ODT1 relative to CK1)
  with `endpoints` U4 to U12 (existing per-group endpoints); limit from the ecp5-ddr3 pack's
  addr_cmd template (FPGA-TN-02038 Table 16.1 item 9.10) — no new limit values.
- CK1 pair skew with the pack's ck_pairs limit, measured U4 to U12.
- Triage verdicts for every new finding in docs/triage/butterstick.md and butterstick.yaml.
- Tests: new findings are listed and each has a verdict; existing rank-0 findings unchanged.

**Done when:** tests pass; pushed.

**Out of scope:** init changes; T-branch measurement; new limit values.
