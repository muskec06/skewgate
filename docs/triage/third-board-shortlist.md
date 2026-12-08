# Phase 8/04 — third-board shortlist

Collected 2026-12-08 from the public repository pages (README and license files).
No board is added until the owner approves one (license decision, step 04).

| Candidate | FPGA | Memory | KiCad | License | Note |
| --- | --- | --- | --- | --- | --- |
| orangecrab-fpga/orangecrab-hardware | Lattice ECP5-25F/85F (csfBGA285) | DDR3L x16, soldered | not stated on page (to verify) | CERN-OHL-1.2 (hardware), MIT (gateware) | different vendor; small board |
| butterstick-fpga/butterstick-hardware | Lattice ECP5 25F/85F (BGA381) | 2x DDR3L MT41K x16, soldered | not stated on page (to verify) | CERN-OHL-1.2 (hardware) | different vendor; two-chip DDR3 bus |
| antmicro/lpddr4-test-board | Xilinx XC7K70T-FBG484 | DDR4 SO-DIMM connector (no soldered DDR) | 9.x | Apache-2.0 | same vendor as boards 1–2 |
| antmicro/sodimm-ddr5-tester | Xilinx XC7K160T-FFG676 | DDR5 SO-DIMM slot | yes, version not stated | Apache-2.0 | needs a DDR5 rule pack (none yet) |

Recommendation: butterstick-hardware — different FPGA vendor (needs a Lattice ECP5
pack, which tests that packs are data), soldered DDR3L so the existing ddr3 pack
applies. CERN-OHL-1.2 allows redistribution with the notice kept; the owner must
confirm it is acceptable next to AGPL + commercial (files stay outside the wheel and
are fetched by scripts/fetch_boards.sh, as in D-035).
