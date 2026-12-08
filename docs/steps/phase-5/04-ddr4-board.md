# 04 — 10–12 layer DDR4 board

**Goal:** Run all tiers on a second, denser open board.

**To do**
- Owner note (2026-12-08): antmicro/kintex-410t-devboard (Kintex-7 + DDR3L, Apache-2.0) may be used as the second board.
- Search for an open FPGA + DDR4 board in KiCad, 10–12 layers, with a license that allows redistribution; present the shortlist and stop until the owner approves one (license decision, CLAUDE.md "Stop and ask").
- After approval: add it as in phase-4/01 (boards/README.md record), write its constraints.yaml with the ddr4 pack, run tiers 1–3 and triage findings.
- Record run times per tier against the budgets.

**Done when:** owner approved the board; constraints and triage notes committed; pushed.

**Out of scope:** HDI boards, fixing the board.
