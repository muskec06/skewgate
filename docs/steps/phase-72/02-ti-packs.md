# 02 — Packs for TI AM6x

**Goal:** a board with a TI AM62x, AM62A/P/D, AM64x or J722S (AM67x) is judged by TI's limits, not by AMD's.

**To do**
- rules/ti-*.yaml with the numbers of docs/triage/pack-sources.md, "Processors, second family", read again from the PDFs (they open without an
  account). What is not checked goes into the notes: vias per net, spacing, the 20 % target for layout tools.
- DDR4: the ps are lengths at 5 mil per ps, microstrip divided by 1.1. Decide how to judge them (D-294 is the case without a speed).
- LPDDR4: DQ against DQS is not the same on both sides (-49 or -50 to +150 ps, J722S 0 to 25): `clock` with a lag window on the lane, as the
  addresses of STM32MP1. CK minus DQS is 0 to 3 tCK: give the ps at the highest data rate of the guide.
- Package delays: LPDDR4 limits count them. Without a file or die lengths the findings are not decided (D-297, so far for lengths only).
- constraints/init.py knows the parts by value (AM62x, AM6232, AM625, XJ722S, ...). FPGA and STM32MP boards: the same constraints as before.
- README, docs/constraints.md.

**Done when:** `init` on the three public boards picks the right pack; the other boards' output is unchanged; tests; pushed.

**Out of scope:** pin tables of processors; TI's older parts (AM335x, AM57x).
