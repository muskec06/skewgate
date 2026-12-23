# 02 — I/O pack for Zynq-7000

**Goal:** `constraints init` on a Zynq board no longer says "no family pack yet".

**To do**
- rules/zynq7.yaml with the `io_standards` t2.fpga_pins needs, every value cited from the vendor's documents (PDFs read
  in the scratch folder, not committed; D-096). PS pins are fixed: MIO banks and PS_DDR are not PL banks.
- `FAMILIES["zynq7"].pack` set; init writes the `fpga` entry; test on a small fixture.
- Run on both Zynq boards; each new finding gets a verdict.

**Done when:** both boards run t2.fpga_pins as far as the board file allows, no open row; pushed.

**Out of scope:** pin files the boards' projects do not hold.
