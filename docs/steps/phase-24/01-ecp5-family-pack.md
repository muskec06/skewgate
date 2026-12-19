# 01 — ECP5 family pack

**Goal:** t2.fpga_pins can check an ECP5 bank's VCCIO against its pins' I/O standards from cited Lattice data.

**To do**
- rules/ecp5.yaml: `io_standards` entry `ecp5` (VCCIO per IO_TYPE: LVCMOS33/25/18/15/12, SSTL15_I/II, SSTL135_I/II, LVDS, ...) from Lattice FPGA-TN-02032 (ECP5 sysIO Usage Guide), each value with document, revision and table; values not found verbatim stay `verified: false` with the gap named.
- Pin-function patterns for ECP5 pad names where the footprint gives them (PCLK, GR_PCLK); notes for what is not covered.
- Tests: the pack validates; every vcco value has a source.

**Done when:** tests pass; pushed.

**Out of scope:** reading LPF files (step 02); changing init.
