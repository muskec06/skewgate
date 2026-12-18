# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-17/01-release-0-2](steps/phase-17/01-release-0-2.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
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
| [01-release-0-2](steps/phase-17/01-release-0-2.md) | pending | |
| [02-action-base-diff](steps/phase-17/02-action-base-diff.md) | pending | |
| [03-t2-via-stub-speed](steps/phase-17/03-t2-via-stub-speed.md) | pending | |
| [04-phase17-gate](steps/phase-17/04-phase17-gate.md) | pending | |

## Open items

- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase16-gate — done (5fd2905)
- What exists: scripts/gate_phase16.py -> evals/phase16_gate.json (t1_wall 8.9 s, threaded = sequential DRC, diff of a seeded fault, HTML verdicts, gates 5/8-15 fresh), report docs/reports/2026-12-18-phase-16-phase-end.md, docs/steps/phase-17/01-04
- Next step will use: pyproject.toml (version), CHANGELOG.md (Unreleased), tests/test_package.py, tests/data/golden/*.html, README.md
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 (about 10 min)
- Decision: D-100 (phase 17 = Review in CI)
- Open/problem: none for the owner

### 03-html-verdicts — done (179db53)
- What exists: report/html.py render_html(report, triage, previous) (_verdict, verdict/change columns, review header lines), cli `check --previous`, ci.py/action.yml `previous`, goldens bus_skewed_baseline.html and bus_skewed_previous.html, baseline.load_triage accepts YAML booleans
- Next step will use: scripts/gate_phase15.py as template, scripts/run_gates.py, evals/runtimes.json (t1_wall), tests/test_file_checks.py, tests/test_findings_diff.py, tests/test_report_html.py
- Run: uv run pytest -q tests/test_report_html.py
- Decision: D-099
- Open/problem: none

### 02-findings-diff — done (4d1c017)
- What exists: skewgate/report/diff.py (diff_reports -> FindingsDiff, lines, markdown, CHANGE_FRACTION 0.01), cli.py `diff` command and _load_report, tests/test_findings_diff.py, docs/workflows.md "Review a board change"
- Next step will use: skewgate/report/html.py (HTML report), skewgate/report/baseline.py (load_triage), cli.py check --baseline
- Run: uv run skewgate diff old/findings.json out/findings.json --out out/diff.md
- Decision: D-098
- Open/problem: none
