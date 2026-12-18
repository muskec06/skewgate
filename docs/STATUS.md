# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-21/02-explain](steps/phase-21/02-explain.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-18-phase-20-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20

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
| 21 | Onboarding | 4 | active |

## Phase 21 — Onboarding

| Step | State | Commit |
| --- | --- | --- |
| [01-constraints-init](steps/phase-21/01-constraints-init.md) | done | artix 7/7, DDR4 30/30 groups as committed |
| [02-explain](steps/phase-21/02-explain.md) | pending | |
| [03-quickstart](steps/phase-21/03-quickstart.md) | pending | |
| [04-phase21-gate](steps/phase-21/04-phase21-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 01-constraints-init — done (9440315)
- What exists: skewgate/constraints/init.py (build -> InitResult(text, packs, notes), layer_roles, memory_pack), cli `constraints init BOARD --out --pack --force`, tests/test_constraints_init.py, docs/constraints.md "Start from the board"
- Next step will use: skewgate/checks/registry.py (registered CheckSpec list), skewgate/report/methods.py (METHODS), skewgate/report/coverage.py (GROUP_LIMITS), skewgate/cli.py (app commands), docs/rules.md
- Run: uv run pytest -q tests/test_constraints_init.py
- Decision: D-113
- Open/problem: butterstick (/FPGA-DDR3L/DQ0) does not fit the pack regexes; init writes layers only and says so

### 04-phase20-gate — done (bd9a099)
- What exists: scripts/gate_phase20.py -> evals/phase20_gate.json (reference "not checked" 15 items, 893/893 findings with a method on 4 boards, runtimes fresh, gates 5/8-19 fresh), report docs/reports/2026-12-18-phase-20-phase-end.md, docs/steps/phase-21/01-04
- Next step will use: skewgate/cli.py constraints_app, rules/*.yaml + skewgate/constraints/packs.py (resolve, lane templates), skewgate/constraints/schema.py (ConstraintSet, Layer, Group), boards/*/constraints.yaml for comparison
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 17 18 19 20 (about 75 min)
- Decision: D-112 (phase 21 = Onboarding)
- Open/problem: gate 16 failed once under load (T1 10.4 s); passed on rerun

### 03-runtimes-after-repeatability — done (9860557)
- What exists: evals/runtimes.json rerun (artix t1_wall 8.9, t2 14.2, t3 440.5 s; DDR4 t3 38.2; butterstick 7.9; HDI 1.1), docs/t3.md run-time table and openEMS cost note
- Next step will use: scripts/gate_phase19.py as template, evals/runtimes.json (git log date vs skewgate/sim/openems.py), skewgate/report/coverage.py, skewgate/report/methods.py, scripts/run_gates.py
- Run: uv run python scripts/runtimes.py (about 9 min)
- Decision: none (openEMS section about 85 s; 5 sections far inside max_minutes 60; no default changed)
- Open/problem: none
