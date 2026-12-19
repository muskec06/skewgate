# 03 — ECP5 pins on butterstick and in init

**Goal:** butterstick's FPGA banks are screened, and init writes an fpga entry on ECP5 boards.

**To do**
- init: ECP5 family now has a pack (ecp5): write the `fpga:` entry as for Artix-7.
- boards/butterstick: an LPF for the board only if one with a redistribution-friendly license exists upstream (record it in boards/README.md); otherwise the fpga entry without `lpf` and the skip reason named in docs/triage/butterstick.md.
- Tests: init on butterstick writes `family: ecp5`; T2 findings change only by t2.fpga_pins rows (listed in the handoff note).

**Done when:** tests pass; pushed.

**Out of scope:** writing an LPF by hand for butterstick.
