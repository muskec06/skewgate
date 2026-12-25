# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-56/04-phase56-gate](steps/phase-56/04-phase56-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-25-phase-55-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate PASS with the owner's pkg_delays.csv, D-096) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | done (gate PASS) |
| 14 | Coverage II | 4 | done (gate PASS) |
| 15 | Workflow | 4 | done (gate PASS) |
| 16 | Review speed | 4 | done (gate PASS) |
| 17 | Review in CI | 4 | done (gate PASS) |
| 18 | Speed II | 4 | done (gate PASS) |
| 19 | Repeatability | 4 | done (gate PASS) |
| 20 | Transparency | 4 | done (gate PASS) |
| 21 | Onboarding | 4 | done (gate PASS) |
| 22 | Onboarding II | 4 | done (gate PASS) |
| 23 | Second FPGA vendor | 4 | done (gate PASS) |
| 24 | ECP5 pins | 5 | done (gate PASS) |
| 25 | Two ranks | 4 | done (gate PASS) |
| 26 | Fly-by | 4 | done (gate PASS) |
| 27 | Fly-by II | 7 | done (gate PASS) |
| 28 | DIMM and naming | 4 | done (gate PASS) |
| 29 | Outer-layer delay | 4 | done (gate PASS) |
| 30 | Stackup tolerance | 4 | done (gate PASS) |
| 31 | Release 0.4.0 | 4 | done (gate PASS) |
| 32 | Crosstalk along the route | 4 | done (gate PASS) |
| 33 | Rules in KiCad | 5 | done (gate PASS) |
| 34 | Release 0.5.0 | 4 | done (gate PASS) |
| 35 | Field validation II | 4 | done (gate PASS) |
| 36 | One signal, Zynq pins | 4 | done (gate PASS) |
| 37 | Release 0.6.0 | 4 | done (gate PASS) |
| 38 | Solve instead of screen | 4 | done (gate PASS) |
| 39 | Every section solved | 4 | done (gate PASS) |
| 40 | Solved on every change | 4 | done (gate PASS) |
| 41 | Tolerance and ranking | 4 | done (gate PASS) |
| 42 | What would meet the limit | 4 | done (gate PASS) |
| 43 | Planes as filled | 4 | done (gate PASS) |
| 44 | Release 0.9.0 | 4 | done (gate PASS) |
| 45 | Sound input | 4 | done (gate PASS) |
| 46 | Planes to act on | 4 | done (gate PASS) |
| 47 | UltraScale+ | 7 | done (gate PASS) |
| 48 | Release 0.10.0 | 4 | done (gate PASS) |
| 49 | Blind runs | 9 | done (gate PASS) |
| 50 | Third round, release 0.11.0 | 5 | done (gate PASS) |
| 51 | DDR4 and x8 by the balls | 4 | done (gate PASS) |
| 52 | LPDDR4 | 4 | done (gate PASS) |
| 53 | PolarFire and an LPDDR4 board | 4 | done (gate PASS) |
| 54 | PolarFire DDR and 0.12.0 | 4 | done (gate PASS) |
| 55 | Other FPGA makers | 4 | done (gate PASS) |
| 56 | What the report says first | 4 | active |

## Phase 56 — What the report says first

| Step | State | Commit |
| --- | --- | --- |
| [01-own-first](steps/phase-56/01-own-first.md) | done | c316f8a |
| [02-cited-before-guessed](steps/phase-56/02-cited-before-guessed.md) | done | 92cb453 |
| [03-release-0130](steps/phase-56/03-release-0130.md) | done | 6db8a9f |
| [04-phase56-gate](steps/phase-56/04-phase56-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 7.4 s, 6.9 s with a mask range in both values (gate 30 rerun in 35/03).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk judges no committed board (D-158, D-161): no cited DDR noise limit; with a rise time alone it lists the largest noise (D-197). Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-release-0130 — done (6db8a9f)
- What exists: version 0.13.0 (pyproject, CHANGELOG, goldens, docs/review.md); tests/data/findings-0.12.0.json written by the code of e8ca422.
- Next step will use: gate_phase54.release / old_report as the model (VERSION 0.13.0, OLD 0.12.0); causes.py `headline`, `worst`; gate_phase55's parts.
- Run: `uv run pytest -q -m package tests/test_package.py`
- Decision: none. Own findings of the nine boards here are the same with the code of 0.12.0 and 0.13.0.
- Open/problem: not published (D-093, the owner's decision).

### 02-cited-before-guessed — done (92cb453)
- What exists: causes.py `worst`, `causes(findings, unverified)`; packs.py `unverified_sources`; `Report.unverified` in findings.json.
- Next step will use: docs/steps/phase-54/03-release-0120.md; tests/data/findings-0.11.0.json as the model for findings-0.12.0.json
  (it has to come from the code of tag-less 0.12.0, commit e8ca422, on flyby-fixture).
- Run: `uv run pytest -q tests/test_report_order.py`
- Decision: D-249 (guesses after cited limits, two per cause among the worst).
- Open/problem: none.

### 01-own-first — done (c316f8a)
- What exists: skewgate/report/causes.py `headline`, `capped`, `by_kicad`; summary and page count KiCad's DRC apart and after the own findings.
- Next step will use: write.py `_worst_first`, causes.py `causes`; the source of a finding (init's end in "guess: check").
- Run: `uv run pytest -q tests/test_report_order.py`
- Decision: D-248 (apart, "499 or more"; findings.json unchanged). Own error/warning here: artix 61/19, butterstick 60/0, tester 24/49,
  flyby 3/5, hdi 4/2, mpsoc 4/0, polarfire-som 0/0, zynq7020 24/1, zynq7035 101/135.
- Open/problem: library warnings stay findings, so that older reports compare.
