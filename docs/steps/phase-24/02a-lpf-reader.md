# 02a — LPF pin constraints for t2.fpga_pins

**Goal:** t2.fpga_pins reads Lattice LPF files as it reads XDC files.

**To do**
- skewgate/board/lpf.py: `LOCATE COMP "<port>" SITE "<pin>"` and `IOBUF PORT "<port>" IO_TYPE=<std>` (also grouped IOBUF lines) into the same port -> (pin, standard) model skewgate/board/xdc.py returns; unknown lines counted, not fatal.
- FpgaSpec: `lpf` next to `xdc` (exactly one of them), documented in docs/constraints.md.
- Tests on a small LPF fixture written for this repo (sheet-path nets, both line forms, comments).

**Done when:** tests pass; pushed.

**Out of scope:** fetching third-party LPF files (step 03).
