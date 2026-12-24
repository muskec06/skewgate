# 01 — All 7-series parts

**Goal:** `init` knows Kintex-7, Virtex-7 and Spartan-7 as it knows Artix-7.

**Read:** constraints/init.py `FAMILIES`; rules/artix7.yaml (UG471 Table 1-55 covers all 7-series SelectIO); rules/ddr3.yaml

**To do**
- One pack for the 7 series, the names `artix7` and `zynq7` stay usable; the same UG471 table, HP bank standards included.
- `init` finds XC7K, XC7V and XC7S (and the XA and XQ forms). Check in UG586 whether the DDR3 limits differ by family.
- data-center-dram-tester (XC7K160T) gets a family pack; triage what t2.fpga_pins says there, if anything.

**Done when:** tests for one part of each family; triage of all boards OK; pushed.

**Out of scope:** which standards a bank type (HR, HP) offers.
