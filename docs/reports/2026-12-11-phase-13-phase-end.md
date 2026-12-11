# skewgate progress report — 2026-12-11 — phase 13 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase13_gate.json.

## Summary
Phase 13 (release readiness) passed its gate. Tier 3 is documented per section kind with its
measured value, limit, reference and what it does not model (docs/t3.md). skewgate is at
version 0.1.0 with a CHANGELOG; the built wheel installs into a fresh venv and runs tiers 1-3 on
the HDI fixture outside the repo. CI now runs tier 3 on that fixture on every push and fails on
a false, untriaged or missed finding. Nothing was published to a package index.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-user-docs | fac3d2e | docs/t3.md: kinds, budget, calibrated screen, run-time record |
| 02-version-and-wheel | 448c1ac | 0.1.0, CHANGELOG, wheel test with tiers 1-3 on the HDI fixture |
| 03-ci-end-to-end | 602fb23 | scripts/compare_triage.py; CI tier-3 run on the fixture (1.6 s) |
| 04-phase13-gate | see STATUS | Gate 13 PASS; phase 14 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 263 fast + 5 slow green; kicad-marked unchanged | 259 + 4 | green |
| Wheel install test (fresh venv, tiers 1-3) | pass, 4 s | tier 2 on test data | pass |
| CI HDI fixture vs triage | 4 true / 0 false / 0 missed; GitHub run green | not in CI | 0 false, 0 missed |
| Reference board T1 / T2 / T3 | 6.1 s own (+15.2 s kicad-cli) / 25.8 s / 275 s | same | 10 s / 5 min / hours |
| Gates 5, 8-12 | PASS (no package code change since gate 12, D-082) | PASS | PASS |

## New decisions
- D-081: version 0.1.0, CHANGELOG, wheel test also marked slow.
- D-082: earlier gate results are reused only while skewgate/, rules/, boards/ are unchanged.
- D-083: phase 14 = Coverage II.

## Risks and open points
- Inner-layer single-ended impedance has no T3 solve (openEMS covers outer layers only) → phase 14/01.
- Crosstalk is judged per single aggressor → phase 14/02.
- Publishing to a package index → owner decision.
- D-079: kicad-cli DRC (15 s) is outside the T1 10 s budget; moving it to T2 is the other option → owner.
- The 33 artix-dc-scm rows need Vivado package delays (`pkg_delays.csv`, AMD account) → owner.

## Next
- phase-14/01 inner impedance solve, 02 multi-aggressor crosstalk, 03 `--baseline`, 04 gate.
- Needed from the user: yes/no on publishing, yes/no on D-079, `pkg_delays.csv` when possible.
