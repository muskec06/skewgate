# 02b — ECP5 pin-to-bank map from the device pinout

**Goal:** t2.fpga_pins knows the bank of every ECP5 pin, so bank VCCIO is checked against the IO_TYPE.

**To do**
- ECP5 pin functions carry no bank (D-124). Read the bank per ball from the Lattice device pinout file (CSV from the device's product page: PAD, Pin/Ball Function, Bank, ..., one column per package) through a new optional FpgaSpec field `pinout`; the file is user data like pkg_delays.csv and is never committed (D-096).
- skewgate/board/ reads the file (format knowledge stays there, D-015); t2.fpga_pins uses the map when the family's io_bank finds no bank.
- Tests on a small synthetic pinout fixture written for this repo (header and column order as documented; no Lattice content copied).

**Done when:** tests pass; pushed.

**Out of scope:** fetching or committing Lattice pinout files.
