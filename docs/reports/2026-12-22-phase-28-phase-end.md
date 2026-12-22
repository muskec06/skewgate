# skewgate progress report — 2026-12-22 — phase 28 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase28_gate.json.

## Summary
Phase 28 (DIMM and naming) passed its gate. `_T`/`_C` pairs are judged like `_P`/`_N`, a board routed to a
DIMM socket gets the cited DIMM limits, and a length error on tightly tuned nets was found and fixed. The rest
of the spread on zynq7035-som is the outer-layer speed, which phase 29 takes up.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 28/01 tc-pair-names | 27daacd | one list of pair suffixes for all checks |
| 28/02 dimm-windows | 3318c26 | `topology: dimm`; ddr4 CK to DQS +/-150 ps at the socket (UG583 Table 43) |
| 28/03 zynq-verdicts | 5531eaf | overlapping tuning arcs are no shortcut; 14 findings re-triaged |
| 28/04 phase28-gate | 03a53eb | gate PASS after moving KiCad DRC to tier 2; phase 29 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 400 fast + 13 slow/kicad/package green | 394 fast + 13 | green |
| T1 wall, reference board (gate 16) | 5.0 s | 10.8 s (with KiCad DRC, gate failed) | < 10 s |
| `_T`/`_C` vs `_P`/`_N`, same board | 21 of 21 findings equal | not checked | equal |
| data-center-dram-tester, DIMM window | 16 clock lag findings, all triaged | component window | cited window |
| zynq7035-som verdicts | 6 true, 8 undecided | 14 undecided | a reason each |
| Trunk segments vs designer's readings, his layer speeds | -0.1 ps mean, 2.6 ps s.d. | -2.5 / 4.2 (our speeds) | explained |

## New decisions
- D-145 pair suffixes; D-146 DIMM topology; D-147 length joins and the verdict rule;
  D-148 KiCad DRC is a tier-2 check (owner); D-149 phase 29.

## Risks and open points
- Outer-layer speed ignores solder mask and pair coupling: moves t1.skew by several ps → phase 29.
- `--tier 1` no longer shows KiCad DRC findings; they come with `--tier 2`. 29/02 must keep T1 under 10 s.
- DIMM impedance (UG583 Table 38) is not swapped in for DIMM boards → later phase.
- zynq7035-som C111.1: via and pad overlap by a nominal 0.003 mm → look at it in KiCad 10.

## Next
- 29/01 mask in the solver; 29/02 solved speeds; 29/03 re-screen; 29/04 gate.
- Needed from the user: nothing.
