# 03 — Packs for STM32MP1 and STM32MP2

**Goal:** a board with an STM32MP is judged by ST's limits, not by AMD's.

**To do**
- rules/stm32mp1-*.yaml (AN5122 Rev 3, AN5692 Rev 1) and rules/stm32mp2-*.yaml (AN5724 Rev 4) with the numbers of
  docs/triage/pack-sources.md; notes for what is not checked. STM32MP21 has a wider clock window.
- constraints/init.py knows the parts by their value (STM32MP13x, 15x, 21x, 23x, 25x) and picks the pack by the memory, as for the FPGA
  makers of phase 55. Zynq, FPGA boards: the same constraints as before.
- docs/rules.md, README: which processors are read, and that the others get no limits of their maker.

**Done when:** `init` on the four routed boards picks the right pack; the FPGA boards' output is unchanged; tests; pushed.

**Out of scope:** pin tables of processors; other families.
