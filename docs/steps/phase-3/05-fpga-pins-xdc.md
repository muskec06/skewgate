# 05 — FPGA pins, banks and clocks from XDC

**Goal:** Board nets agree with the FPGA pin constraints file.

**To do**
- `skewgate/board/xdc.py`: own reader for the subset of XDC used for pins: `set_property PACKAGE_PIN`, `IOSTANDARD`, `create_clock` ports; get_ports with buses and escaped names.
- Map XDC ports to board nets through the FPGA footprint's pads (refdes from constraints).
- Check `t2.fpga_pins`: port pin differs from the board's pad for that net; net on a pad with no port; IOSTANDARD voltage not matching the bank's VCCO net (bank map from constraints / artix7 pack); clock ports on non clock-capable pins (pin-function names from the footprint).
- Small XDC and board fixture with one swapped pin, one wrong bank voltage and one clock on a regular pin.

**Done when:** tests green; check clean; pushed.

**Out of scope:** Vivado project parsing, timing constraints beyond create_clock.
