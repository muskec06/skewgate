# skewgate progress report — 2026-12-09 — phase 11 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase11_gate.json.

## Summary
Phase 11 (solver reach) passed its gate. The T3 budget now gives each solvable section kind a
slot, so the DDR4 board gets its first solved differential pair (DQS17, a true finding by the
rule) and its via stubs are checked. Via stubs are solved as quarter-wave resonances. kicad-cli
now loads the generated HDI fixture, so KiCad's DRC runs on it.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-t3-budget-per-kind | d2ec492 | Best section of each solvable kind first, rest by score |
| 02-via-stub-resonance | 832c403 | Stub f = c / (4 L sqrt(eps_r)) against 2 x f_max |
| 03-kicad-loadable-fixtures | dd3539e | Buried vias written as blind (KiCad 9), outline, zone priorities, HDI rules |
| 04-phase11-gate | see STATUS | Gate 11 PASS; phase 12 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 264 passed (incl. slow/kicad) / green | 260 / green | green |
| DDR4 T3 kinds solved (5 slots) | via_stub 2, impedance 2, diff_impedance 1 | impedance 5 | every solvable kind |
| Stub resonance vs hand value (2 mm, eps_r 4) | 18.737 GHz (0 %) | n/a | <= 1 % |
| Stub resonance on boards | DDR4 25.6 GHz, HDI DQ7 53.5 GHz vs 10 GHz | n/a | >= 2 x f_max |
| kicad.drc on HDI fixture | runs; 4 fixture artefacts, no board fault | failed to load | runs |
| Gate 5 (DDR4, T1–T3) | PASS, 11 true / 0 false | 11 / 0 | PASS |
| ButterStick tiers 1-3 (gate 8) | 8.3 s, 40 true / 0 false | 7.1 s, 40 / 0 | 0 false |
| Gates 8, 9, 10 | PASS | PASS | PASS |

## New decisions
- D-073: T3 budget per section kind.
- D-074: via-stub quarter-wave resonance, 2 x f_max margin (skewgate screening value).
- D-075: KiCad-loadable fixture output; remaining kicad.drc findings are fixture artefacts.
- D-076: phase 12 = Hardening.

## Risks and open points
- The 2 x f_max stub margin is a skewgate screening value, not a vendor number.
- The KiCad reader calls an inner-only "blind" via blind; IPC-2581 calls it buried → phase 12/01.
- The crosstalk screen is 3-9x above the solve on DDR4 sections → phase 12/02.
- The 33 artix-dc-scm rows need Vivado package delays (`pkg_delays.csv`, AMD account) → owner.

## Next
- phase-12/01 via kind from span, 02 screen calibration per band, 03 run-time record, 04 gate.
- Needed from the user: Vivado `pkg_delays.csv` export when possible; nothing else.
