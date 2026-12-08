# 04 — 10–12 layer DDR4 board

**Goal:** Run all tiers on a second, denser open board.

**To do**
- Owner note (2026-12-08): antmicro/kintex-410t-devboard (Kintex-7 + DDR3L, Apache-2.0) may be used as the second board.
- Search for an open FPGA + DDR4 board in KiCad, 10–12 layers, with a license that allows redistribution; present the shortlist and stop until the owner approves one (license decision, CLAUDE.md "Stop and ask").
- After approval: add it as in phase-4/01 (boards/README.md record), write its constraints.yaml with the ddr4 pack, run tiers 1–3 and triage findings.
- Record run times per tier against the budgets.

**Shortlist (2026-12-08, awaiting owner):**
- antmicro/data-center-dram-tester (Data Center RDIMM DDR4 Tester): Kintex-7 XC7K160T-FFG676 + DDR4 RDIMM slot, 12 Cu layers, Apache-2.0, KiCad 7 file (version 20221018; parser may need small additions), 64 MB. Fits the DDR4 goal.
- antmicro/kintex-410t-devboard: Kintex-7 410T + DDR3L, 10 Cu layers, Apache-2.0, KiCad 9 file, 85 MB. Denser, but DDR3L (ddr3 pack, not ddr4).

**Done when:** owner approved the board; constraints and triage notes committed; pushed.

**Out of scope:** HDI boards, fixing the board.
