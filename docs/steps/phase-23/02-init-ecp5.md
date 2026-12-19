# 02 — init picks the ECP5 pack

**Goal:** `constraints init` on an ECP5 board writes the ecp5-ddr3 pack instead of the Xilinx-valued ddr3 pack.

**To do**
- skewgate/constraints/init.py: FPGA family from footprints (LFE5U/LFE5UM -> ecp5); the memory pack follows the FPGA vendor where a vendor pack exists; notes say which pack and why.
- Tests on the four boards: artix and DDR4 output unchanged; butterstick gets ecp5-ddr3 and no "fit no pattern" note for LDQS/UDQS/LDM/UDM.
- docs/constraints.md: pack choice table.

**Done when:** tests pass; pushed.

**Out of scope:** ECP5 pin/bank (t2.fpga_pins) data.
