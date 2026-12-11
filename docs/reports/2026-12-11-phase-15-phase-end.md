# skewgate progress report — 2026-12-11 — phase 15 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase15_gate.json, evals/gate_runs.json.

## Summary
Phase 15 (workflow) passed its gate. A new T2 check, t2.return_via, flags vias that move a group
net to another reference plane layer without a return via of a shared plane net nearby; the HDI
fixture gained a fourth seeded fault for it (DQ5, 1.24 mm against 1 mm). `skewgate triage
init/update` starts and maintains the triage files that `--baseline` reads. T3 solves its
own-solver sections in parallel processes; openEMS runs go in parallel only with `t3.workers`.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-return-path-vias | f75adc1 | t2.return_via + `max_return_via`; HDI fixture fault 4 |
| 02-triage-init | cb690e6 | `triage init/update`; HDI round trip gives the hand-triage keys |
| 03-parallel-t3 | 8a479b9 | Process pool for own-solver sections; `t3.workers` for openEMS |
| 04-phase15-gate | see STATUS | Gate 15 PASS; gates 5, 8-14 rerun on the current code; phase 16 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 284 fast + 5 slow green | 275 + 5 | green |
| HDI fixture seeded faults | 4 found, 0 false, 0 untriaged | 3 | all found |
| t2.return_via on HDI fixture | DQ5 only (both ends) | n/a | seeded only |
| Triage init vs hand triage (HDI) | same 4 keys; `--baseline` exit 0 | n/a | same keys |
| Reference board t3.field_solve | 245 s default, 163 s with workers 4 (same findings) | 249 s | hours |
| Reference board T1 | 5.6 s own + 8.5 s kicad-cli DRC (sequential) | 5.4 + 8.8 s | 10 s |
| Gate 5 / gate 8 | 11 true / 0 false; 40 true / 0 false | same | 0 false |

## New decisions
- D-089: t2.return_via and `max_return_via` (no rule pack value yet).
- D-090: `triage init/update`.
- D-091: parallel T3 sections and `t3.workers`.
- D-092: phase 16 = Review speed.

## Risks and open points
- No vendor distance for return vias is recorded in the packs; the check runs only where a board sets it.
- openEMS runs in parallel share the cores (163 s, not 245/4); left opt-in.
- Publishing to a package index; D-079 (kicad-cli DRC in the T1 budget) → owner. Phase 16/01 runs
  DRC next to the own checks, which should bring the reference T1 wall time near 9 s either way.
- The 33 artix-dc-scm rows need Vivado package delays (`pkg_delays.csv`, AMD account) → owner.

## Next
- phase-16/01 concurrent kicad-cli DRC, 02 `skewgate diff`, 03 HTML with verdicts, 04 gate.
- Needed from the user: yes/no on publishing, yes/no on D-079, `pkg_delays.csv` when possible.
