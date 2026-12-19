# 03 — butterstick constraints from the pack

**Goal:** the butterstick constraints file is short and its limits come from the pack, with no change in findings.

**To do**
- boards/butterstick/constraints.yaml: `includes: [ecp5-ddr3]`, prefix, endpoints, rank-0 address/command and the T2 group kept as board entries; hand-written lane groups removed where the pack gives the same nets and limits.
- `constraints init --compare` on butterstick: no group difference except documented ones; T1/T2 findings before and after are identical (test).
- docs/triage/butterstick.md: one line on the change.

**Done when:** findings identical; tests pass; pushed.

**Out of scope:** new limits not in FPGA-TN-02038.
