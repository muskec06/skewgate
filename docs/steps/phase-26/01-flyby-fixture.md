# 01 — Synthetic fly-by fixture board

**Goal:** a board with an on-board fly-by bus exists in the repo, so per-device checks can be tested
(no committed board routes one: artix-dc-scm has one DRAM, the DDR4 tester uses an RDIMM).

**To do**
- `scripts/make_flyby_fixture.py` (own work, like make_hdi_fixture.py; D-067): FPGA + 4 x16 DRAMs
  in fly-by: CK and address/command daisy-chained with a stub to each DRAM and VTT termination at
  the end; DQ/DQS point to point per DRAM; seeded faults: one long stub, one DRAM whose CK-to-DQS
  delay is out of line with the others.
- boards/flyby-fixture/ (KiCad-loadable, small) + boards/README.md row (AGPL-3.0-only, own work).
- Tests: the board loads; net and pad counts; the seeded geometry is where the script says.

**Done when:** tests pass; pushed.

**Out of scope:** checks; constraints for the board beyond what loading needs.
