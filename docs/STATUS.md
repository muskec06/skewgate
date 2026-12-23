# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-39/03-release-0-7](steps/phase-39/03-release-0-7.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-23-phase-38-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38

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
| 39 | Every section solved | 4 | active |

## Phase 39 — Every section solved

| Step | State | Commit |
| --- | --- | --- |
| [01-solve-every-section](steps/phase-39/01-solve-every-section.md) | done | c0be29f |
| [02-pair-impedance-under-mask](steps/phase-39/02-pair-impedance-under-mask.md) | done | f210274 |
| [03-release-0-7](steps/phase-39/03-release-0-7.md) | pending | |
| [04-phase39-gate](steps/phase-39/04-phase39-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 7.4 s, 6.9 s with a mask range in both values (gate 30 rerun in 35/03).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158, D-161): no cited DDR noise limit. Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 02-pair-impedance-under-mask — done (f210274)
- What exists: sim/microstrip.py `pair_zdiff(OuterSection, level=1)`, `ZDIFF_OUTER_SOURCE`; sim/select.py `mask_note`, `Section.outer` also for pairs; three-way comparison in docs/t3.md
- Next step will use: CHANGELOG "Unreleased"; pyproject, uv.lock, tests/golden, docs/review.md for the version; tests/test_package.py
- Run: uv run pytest -q tests/test_microstrip.py tests/test_diff_impedance.py
- Decision: D-190
- Open/problem: crosstalk is still solved without mask

### 01-solve-every-section — done (c0be29f)
- What exists: sim/select.py `_merge`, `Section.nets/width/length`; checks/t3/field_solve.py `_subject`, `_shared`, `_for_openems`; sim/coupled.py `_grid(refine)`, `_column_width`, `_rows`; new KB_TABLE; verdicts for 43 T3 findings on four boards
- Next step will use: `_solve_differential`, `Section.coupled`/`outer`; sim/microstrip.py `_capacitance(section, odd, air, level)`, `outer_section(..., gap)`
- Run: uv run pytest -q tests/test_coupled.py tests/test_t3_select.py
- Decision: D-188 (every section, one finding per cross-section), D-189 (grid of the 2D solve)
- Open/problem: found on the way: the old grid moved pair impedance by up to 5.9 % and read outer-layer crosstalk too low; fixed here

### 04-phase38-gate — done (9c47a1d)
- What exists: scripts/gate_phase38.py -> evals/phase38_gate.json PASS; run times renewed; tier 3 waits for its process pool; phase-39 step files; report docs/reports/2026-12-23-phase-38-phase-end.md
- Next step will use: checks/t3/field_solve.py `choose`, `_own_solver`, the note and gaps of `field_solve`; sim/select.py `select_sections`; schema.py `T3Budget`; docs/triage/*.yaml
- Run: python3 scripts/run_gates.py 38
- Decision: D-187 (phase 39)
- Open/problem: none
