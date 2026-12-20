# 03 — CK-to-DQS per device

**Goal:** the fly-by skew between CK and each DRAM's DQS (what write leveling must absorb) is measured.

**To do**
- Per DRAM: delay(CK to DRAM n) minus delay(DQS of the lanes on DRAM n), reported in the t1.skew
  note like D-131's branch line; a limit only if a vendor document gives one (Xilinx UG586 for
  7-series MIG DDR3: read the section, cite document, revision and section; otherwise "not judged").
- Tests on the fly-by fixture (seeded DRAM flagged or listed) and butterstick (two ranks).

**Done when:** tests pass; pushed.

**Out of scope:** timing models of write leveling; T3.
