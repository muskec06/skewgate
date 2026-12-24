# 01 — UltraScale and UltraScale+ I/O standards

**Goal:** t2.fpga_pins judges XDC I/O standards on UltraScale and UltraScale+ parts, the ones the ddr4 pack is made for.

**Read:** rules/zynq7.yaml; skewgate/constraints/packs.py; skewgate/checks/t2/fpga_pins.py; tests of the zynq7 pack

**To do**
- rules/ultrascale.yaml: output VCCO per standard from AMD UG571 v1.16 (2025-01-14), Table 1-77 (HP and HR banks) and its table
  for HD banks, read verbatim (docs.amd.com, D-061); the PDF is not committed.
- Compare every value of the file with the table by script; note the standards whose HD value differs, if any.
- Pin names of these parts: `IO_L1P_T0L_N0_DBC_64`, `IO_L11P_T1U_N8_GC_64`, `VCCO_64`, HD banks `IO_L8P_HDGC_45`; clock pins GC,
  HDGC. Cite the packaging guide (UG575, UG1075).

**Done when:** pack validates, tests for bank and clock pin names of HP and HD banks; pushed.

**Out of scope:** which standards a bank type offers; transceivers.
