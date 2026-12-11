# Archived decisions (replaced)

| No | Date | Step | Decision | Reason |
| --- | --- | --- | --- | --- |
| D-017 | 2026-12-08 | 02-board-reader | Board reader accepts file version >= 20240108 (KiCad 8, 9, 10 layouts); nets resolved by code or by name; net classes read from the sibling .kicad_pro JSON | Same s-expr layout since KiCad 8; net classes live in the project file since KiCad 7 | → replaced by D-045
| D-045 | 2026-12-08 | phase-5/04-ddr4-board | Board reader accepts KiCad 7 files (>= 20221018; same layout for what we read); `fpga.die_length_ps_per_mm` turns pad die lengths into package delay when no package_delays file is given | the DDR4 board is KiCad 7 and stores die lengths; with them its pair skews vanish, so routing was matched including the die | (version floor → replaced by D-059)
| D-082 | 2026-12-11 | phase-13/04-phase13-gate | A phase gate may reuse earlier gates' evals/phase{N}_gate.json without rerunning them only when skewgate/, rules/ and boards/ are unchanged since the commit those results came from (git diff checked by the gate script); otherwise the earlier gates are rerun first | Phase 13 changed docs, tests and scripts only; rerunning gates 5 and 8-12 costs about 30 min for the same result | → replaced by D-087
