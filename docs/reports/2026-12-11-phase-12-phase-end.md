# skewgate progress report — 2026-12-11 — phase 12 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase12_gate.json.

## Summary
Phase 12 (hardening) passed its gate. The two board readers now agree on via kinds on every
board with an IPC-2581 export. The crosstalk screen uses a calibrated table per kind and grid
cell instead of one constant: it is safer at wide gaps and 30-40 % lower for wide traces, but
the DDR4 DQ sections gain little (3.4x above the solve). Run times per board and tier are recorded;
skewgate's own T1 on the reference board is 6.1 s, KiCad's DRC adds 15.2 s on top.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-via-kind-from-span | 91ad7ae | KiCad reader derives blind/buried/through from keyword and span |
| 02-screen-calibration-bands | 25a42f0 | 672 solved sections; per-kind, per-cell KB table + 15 % |
| 03-tier-runtime-record | 1d0a308 | evals/runtimes.json for four boards; T1 budget on own checks |
| 04-phase12-gate | see STATUS | Gate 12 PASS; phase 13 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 271 (259 fast + slow/kicad) / green | 264 / green | green |
| Via kinds, KiCad vs IPC-2581 | equal on four_layer, artix-dc-scm, ButterStick | 1 differed on artix | equal |
| Table vs 60 interior solves | worst 0.84 of cell value | n/a | <= 1 |
| Screen / solve (4 DDR4 sections) | 3.4-8.9x, screen >= solve | 3.1-8.9x | screen >= solve |
| Reference board T1 / T2 / T3 | 6.1 s own (+15.2 s kicad-cli) / 25.8 s / 275 s | not tracked | 10 s / 5 min / hours |
| Gate 5 (DDR4) | PASS, 11 true / 0 false | same | PASS |
| ButterStick (gate 8) | 6.8 s, 40 true / 0 false | 8.3 s | 0 false |
| Gates 8-11 | PASS | PASS | PASS |

## New decisions
- D-077: via kind from keyword and span in the KiCad reader.
- D-078: per-kind, per-cell crosstalk calibration table.
- D-079: T1 budget covers skewgate's own work; kicad-cli DRC timed next to it.
- D-080: phase 13 = Release readiness.

## Risks and open points
- D-079 reads the T1 budget without kicad-cli's DRC (15 s on the reference board); if the
  owner wants the whole T1 under 10 s, KiCad DRC has to move to T2 → owner.
- DDR4 DQ screen stays 3.4x above the solve: a far top plane raises the calibrated cell there.
- Remote branch wip/12-02-screen-calibration-bands is left; deleting it needs the owner.
- The 33 artix-dc-scm rows need Vivado package delays (`pkg_delays.csv`, AMD account) → owner.

## Next
- phase-13/01 user docs, 02 version 0.1.0 + wheel test, 03 CI end to end, 04 gate.
- Needed from the user: Vivado `pkg_delays.csv` when possible; a yes/no on D-079.
