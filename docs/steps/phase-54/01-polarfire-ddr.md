# 01 — PolarFire DDR3 and DDR4 packs

**Goal:** DDR3 and DDR4 on PolarFire get their maker's limits.

**To do**
- Packs `polarfire-ddr3` and `polarfire-ddr4` from Microchip's memory controller guide rev. H, 7.1.1.2 and 7.3.2.1 (noted in
  docs/triage/pack-sources.md; read the pages again): address and command to CK +/-100 ps, DQ and DM to DQS +/-25 ps, impedance 40 to 50 and
  90 to 100 ohm for DDR3; DDR4's impedance as its section has it. Lane rules by `derive_from`.
- What the guide gives no number for (skew inside pairs, CK to DQS) gets no limit, and the pack says so.
- init takes them for an `MPF` or `MPFS` part; the note about AMD's limits goes away there.

**Done when:** pack and init tests; the boards here unchanged; pushed.

**Out of scope:** LPDDR3, QDR; bank rules.
