# 04b — Third board: constraints, tiers, triage

**Goal:** All tiers run on ButterStick with constraints whose limits cite Lattice/Micron sources.

**To do**
- DDR3 net names here: `/FPGA-DDR3L/` prefix, LDQS/UDQS, LDM/UDM, two ranks (CS0/1, CK0/1) to U11 and U12. Extend the ddr3 pack derive regexes (data) for a `/` prefix and L/U lanes, or write explicit groups in boards/butterstick/constraints.yaml.
- Limits: Lattice ECP5 memory/layout guidance (find the document; the UG586 values are Xilinx MIG and do not apply as-is). Values stay `verified: false` until the owner checks them.
- Run tiers 1-3, triage every finding in docs/triage/butterstick.{md,yaml}, record times.

**Done when:** tiers ran, every finding triaged; pushed.

**Out of scope:** fixing the board; new checks.
