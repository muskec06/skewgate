# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-17/03-t2-via-stub-speed](steps/phase-17/03-t2-via-stub-speed.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-18-phase-16-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16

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
| 17 | Review in CI | 4 | active |

## Phase 17 — Review in CI

| Step | State | Commit |
| --- | --- | --- |
| [01-release-0-2](steps/phase-17/01-release-0-2.md) | done | |
| [02-action-base-diff](steps/phase-17/02-action-base-diff.md) | done | |
| [03-t2-via-stub-speed](steps/phase-17/03-t2-via-stub-speed.md) | pending | |
| [04-phase17-gate](steps/phase-17/04-phase17-gate.md) | pending | |

## Open items

- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 02-action-base-diff — done (50c87fd)
- What exists: skewgate/ci.py (base_run, _git, --base-ref; diff lines in the summary), action.yml input compare-base (BASE_SHA via env), .github/workflows/ci.yml HDI step via skewgate.ci with the previous commit, tests/test_ci_base.py, docs/workflows.md
- Next step will use: skewgate/checks/t2/via_stub.py, evals/runtimes.json (data-center-dram-tester t2.via_stub 26.1 s), scripts/runtimes.py
- Run: uv run pytest -q tests/test_ci_base.py
- Decision: D-102
- Open/problem: the base run uses the head's skewgate code on the base files (by design)

### 01-release-0-2 — done (f1648bd)
- What exists: pyproject 0.2.0, CHANGELOG "0.2.0 — 2026-12-18", docs/review.md (review loop on the HDI fixture, linked from README), goldens with 0.2.0, gate_phase13.version accepts >= 0.1.0
- Next step will use: skewgate/ci.py (run_ci, _finish, --previous), action.yml (inputs via env), skewgate/report/diff.py (diff_reports, lines), .github/workflows/ci.yml
- Run: uv run pytest -q -m package
- Decision: D-101
- Open/problem: none

### 04-phase16-gate — done (5fd2905)
- What exists: scripts/gate_phase16.py -> evals/phase16_gate.json (t1_wall 8.9 s, threaded = sequential DRC, diff of a seeded fault, HTML verdicts, gates 5/8-15 fresh), report docs/reports/2026-12-18-phase-16-phase-end.md, docs/steps/phase-17/01-04
- Next step will use: pyproject.toml (version), CHANGELOG.md (Unreleased), tests/test_package.py, tests/data/golden/*.html, README.md
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 (about 10 min)
- Decision: D-100 (phase 17 = Review in CI)
- Open/problem: none for the owner
