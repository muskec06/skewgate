# skewgate progress report — 2026-12-08 — phase 5 phase end

## Summary
Phase 5 added the T3 field-solver path (openEMS input/output, section selection), a DDR4 rule pack and a second,
denser board: antmicro/data-center-dram-tester (Kintex-7 + DDR4 RDIMM, 12 layers, Apache-2.0, KiCad 7). Its pad die
lengths act as package delay; with them all 17 pair-skew findings disappear. The gate is not passed: openEMS is not
installed here, so T3 never ran and the solver validation is open (D-046).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-openems-wrapper (partial) | 480c827 | XML input, subprocess run, probe reading, closed-form Z0; slow validation not run. |
| 02-net-selection | 062ad1c | T3 ranks sections by closed-form score within a section/time budget. |
| 03-ddr4-rule-pack | 3644f7f | rules/ddr4.yaml (UG583, unverified) with DBI, BG/ACT/PAR, ECC and KiCad overbar names. |
| 04-ddr4-board | 835046e | Owner-approved DDR4 board: KiCad 7 reading, die-length package delay, triage 47 true / 1 undecided. |
| 05-phase5-gate (partial) | 96038a2 | Gate script; FAIL here because openEMS is missing. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 186 passed, 4 deselected (1 slow skipped) / green | 174 / green | green |
| T1 on DDR4 board (wall, incl. 6.4 s load) | 6.5 s | — | < 10 s |
| T1+T2 on DDR4 board | 30 s | 10 s (artix) | < 5 min |
| T3 on DDR4 board | not run (no openEMS) | — | hours |
| False alarms on DDR4 board | 0 known; 1 undecided (1V0_SYS, needs DRC) | 33 undecided (artix) | 0 |
| Seeded faults detected | not re-run this phase | 8/10 (artix) | all |

## New decisions
- D-042–D-046: openEMS via XML and subprocess; closed-form section ranking and T3 budget; DDR4 pack scope
  (one endpoint pair, x4 lanes against DQS<n>); KiCad 7 files and die-length package delay; phase closed, gate open.

## Risks and open points
- T3 unvalidated: needs an environment with openEMS (owner's machine or a setup script) → owner decides.
- T3 solves single microstrips only; the crosstalk comparison of the gate needs coupled-pair solving.
- die_length_ps_per_mm 6.5 is an assumption (substrate er 3.8); a vendor package file would replace it.
- Artix board: 33 skew findings still wait for the Vivado `pkg_delays.csv` (owner, optional).

## Next
- phase-6/01 IPC-2581 reader, 02 reader equivalence, 03 Altium rules, 04 export/watch/docs, 05 gate.
- Needed from the user: an openEMS-capable environment for T3 (optional); the Vivado CSV (optional).
