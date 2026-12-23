# 02 — DCI reference pins

**Goal:** t2.fpga_pins asks for no port on pins that are no ports. 36/04 found VREF pins; UG471 names two more:
VRN and VRP pins, which hold the precision resistors of DCI (HP banks only).

**To do**
- Read UG471 (scratch folder) on VRN/VRP and the pin function names; same rule as `is_vref` in checks/t2/fpga_pins.py,
  with the source cited. Check what ECP5 has of the kind (FPGA-TN-02032).
- A small fixture for each; the XDC made from the boards in gate 36 no longer leaves such pins out by hand.

**Done when:** tests pass; no finding changes on the seven boards; pushed.

**Out of scope:** checking the resistor values.
