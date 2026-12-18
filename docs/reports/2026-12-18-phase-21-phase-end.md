# skewgate progress report — 2026-12-18 — phase 21 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase21_gate.json, evals/gate_runs.json.

## Summary
Phase 21 (Onboarding) passed its gate. A new user can start from the board file:
`constraints init` writes a skeleton (packs, prefix, endpoints, plane layers; guesses marked
`verified: false`), `skewgate explain` says what each rule measures and when it is skipped, and
docs/quickstart.md takes them to a first report in five commands that a test runs.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-constraints-init | 9440315 | init skeleton; artix 7/7 and DDR4 30/30 groups equal the committed files (D-113) |
| 02-explain | 25630e1 | `skewgate explain [RULE]` for 14 rule ids, tested against the code (D-114) |
| 03-quickstart | f80d717 | tested quick-start page on the HDI fixture; README links it first |
| 04-phase21-gate | see STATUS | Gate 21 PASS; gates 5, 8-20 rerun fresh; phase 22 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 334 fast + 12 slow/kicad/package green | 320 + 12 | green |
| init: validates on the four boards | 4 of 4 | n/a | all |
| init: groups equal to pack-built committed files | 2 of 2 (artix, DDR4) | n/a | all |
| Registered checks with an explain entry | 13 of 13 (14 entries) | n/a | all |
| Quick-start commands with the stated exit (real kicad-cli) | 5 of 5 | n/a | all |
| Reference board T1 wall (gate 16 rerun) | 9.2 s process | 9.1-9.3 s | < 10 s |

## New decisions
- D-113: what `constraints init` writes and how planes and packs are guessed.
- D-114: `skewgate explain` registry, tested against code and docs.
- D-115: phase 22 = Onboarding II.

## Risks and open points
- butterstick nets carry a sheet path (/FPGA-DDR3L/DQ0): init finds no pack there → phase-22/01.
- T1 margin on the reference board is still small (kicad-cli DRC about 8.5 s); run gates on a quiet CPU.
- pkg_delays.csv stays outside git (D-096); gate 4 needs the owner's file in a new container.

## Next
- phase-22: 01 init on sheet-path nets, 02 `init --compare`, 03 `skewgate doctor`, 04 gate.
- Needed from the user: nothing.
