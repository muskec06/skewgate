# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-31/04-phase31-gate](steps/phase-31/04-phase31-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-22-phase-30-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30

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
| 31 | Release 0.4.0 | 4 | active |

## Phase 31 — Release 0.4.0

| Step | State | Commit |
| --- | --- | --- |
| [01-crosstalk-in-use](steps/phase-31/01-crosstalk-in-use.md) | done | 8276a18; reason recorded, screen stays off (D-158) |
| [02-docs-pass](steps/phase-31/02-docs-pass.md) | done | b82efba |
| [03-release-0-4](steps/phase-31/03-release-0-4.md) | done | 31827ef |
| [04-phase31-gate](steps/phase-31/04-phase31-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 6.4 s, 8.0 s with a mask range in both values, zynq7035-som 6.5 s with a thickness range (gate 30). The margin depends on the container: 6.4 to 8.0 s on the same code in one alternating run.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158): the screen and the T3 solve take the smallest gap for the whole coupled length; noise added up piece by piece along the route is a candidate for phase 32.
- `constraints emit-kicad` / `emit-altium` do not read the board, so groups that packs derive are missing (artix-dc-scm: 0 rules); documented in docs/workflows.md, a `--board` option is a candidate for phase 32.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-release-0-4 — done (31827ef)
- What exists: version 0.4.0 (pyproject, uv.lock, goldens, docs/review.md); CHANGELOG "0.4.0" in Changed / Added / Fixed; a findings.json written by the 0.3.0 code reads in `diff` and `--previous`
- Next step will use: scripts/gate_phase19.py `release()` as the model, scripts/gate_phase30.py (verdicts), scripts/run_gates.py 5 8..31 (about 80 min), scripts/runtimes.py for docs/t3.md
- Run: uv run pytest -q -m package
- Open/problem: gates 5 and 8-30 are stale (code and version changed); no git tag set and nothing uploaded (D-093)

### 02-docs-pass — done (b82efba)
- What exists: tests/test_review_page.py (runs docs/review.md, compares excerpts and version), tests/test_docs.py (commands and options of six documents exist); README, review, workflows, rules and t3 corrected
- Next step will use: docs/review.md line "excerpts from skewgate 0.3.0;" (the test fails until it says the new version), pyproject.toml, CHANGELOG.md, tests/data/golden/*.html
- Run: uv run pytest -q tests/test_docs.py tests/test_review_page.py tests/test_quickstart.py
- Open/problem: the run-time table in docs/t3.md is from phase 28; run scripts/runtimes.py in 31/04

### 01-crosstalk-in-use — done (8276a18)
- What exists: search and trial in docs/triage/pack-sources.md; "Values for the crosstalk screen" in docs/constraints.md; new skip reason (checks/t2/crosstalk.py, report/explain.py) and `constraints init` note
- Next step will use: docs/constraints.md, docs/rules.md, docs/t3.md, README.md, tests/test_docs.py
- Run: uv run pytest -q tests/test_explain.py tests/test_not_checked.py tests/test_constraints_init.py
- Decision: D-158 (no pack or board sets rise_time/max_crosstalk)
- Open/problem: skewgate/ and tests changed, so gates 5 and 8-30 are stale until 31/04; the smallest-gap assumption also holds for the T3 crosstalk solve
