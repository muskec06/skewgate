# 02b — Pins left open

**Goal:** t2.fpga_pins does not report pins that the board leaves open.

Found while writing gate 48: on data-center-dram-tester, with an XDC that names every connected pin, the check reported the
open ones too. KiCad gives each open pin a net of its own (`unconnected-(U1-IO_25_13-PadK3)`).

**To do**
- skewgate/board/ says which nets KiCad made for open pins; the check leaves them out. A net with one pad and a name of its own
  is still reported.

**Done when:** no finding on that board with a full XDC; tests; pushed.

**Out of scope:** other checks.
