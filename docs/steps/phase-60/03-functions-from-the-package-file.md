# 03 — Pin functions from the maker's package file

**Goal:** t2.fpga_pins runs on boards whose pads carry no pin functions.

**To do**
- The package file that a person gives for die delays (`fpga.package_delays`) also names each pin's function. Where the board has none, take
  them from there, for t2.fpga_pins and for the processor side in `init` (D-261).
- Say in the report where the functions come from. Without file and functions the check says what it lacks.

**Done when:** t2.fpga_pins gives the same findings on a board with its functions and on the same board without them plus the file; tests on
a hand-written file; pushed.

**Out of scope:** committing makers' files (D-096).
