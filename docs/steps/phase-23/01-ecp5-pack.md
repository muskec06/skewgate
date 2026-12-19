# 01 — Lattice ECP5 DDR3 rule pack

**Goal:** the Lattice limits now written by hand in boards/butterstick/constraints.yaml come from a rule pack that cites them.

**To do**
- rules/ecp5-ddr3.yaml: lane, DQS-lane, DQS-pair, address/command and CK-pair templates with the FPGA-TN-02038 (rev 2.1, Table 16.1) values and the 6.5 ps/mm conversion note, each limit with its source.
- x16 lane names: a derive member may map a named lane (`L` -> 0, `U` -> 1) for `LDQS/UDQS`, `LDM/UDM` (schema field on DeriveMember, documented); ddr3/ddr4 packs unchanged.
- Tests: the pack validates; on butterstick it derives DQ_lane0/1 with LDM/UDM and relative_to LDQS/UDQS, DQS pairs and CK pairs.

**Done when:** tests pass; pushed.

**Out of scope:** changing boards/butterstick/constraints.yaml (step 03); other FPGA families.
