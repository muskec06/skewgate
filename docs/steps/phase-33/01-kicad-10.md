# 01 — KiCad 10 in the container

**Goal:** the checks and tests run with the KiCad version the project targets (CLAUDE.md, D-005).
Today the container has kicad-cli 9.0.9: it cannot load zynq7035-som and drops rules files with ps (D-162).

**To do**
- scripts/install_tools.sh: PPA kicad-10.0-releases; replace an installed KiCad 9.
- Rerun the DRC on the six boards; compare the kicad.* findings and triage baselines with those of 9.0.9; zynq7035-som
  gets its DRC for the first time.
- tests/kicad_probe.py: no skip left with KiCad 10; time of T2 and gate 16 on the reference board.

**Done when:** kicad tests pass without a skip; the differences are recorded in docs/triage; pushed.

**Out of scope:** new rules in the emitted files (02, 03).
