# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-16/04-phase16-gate](steps/phase-16/04-phase16-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-11-phase-15-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15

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
| 16 | Review speed | 4 | active |

## Phase 16 — Review speed

| Step | State | Commit |
| --- | --- | --- |
| [01-concurrent-kicad-drc](steps/phase-16/01-concurrent-kicad-drc.md) | done | t1_wall 8.9 s (was 14.2 s) |
| [02-findings-diff](steps/phase-16/02-findings-diff.md) | done | |
| [03-html-verdicts](steps/phase-16/03-html-verdicts.md) | done | |
| [04-phase16-gate](steps/phase-16/04-phase16-gate.md) | pending | |

## Open items

- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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

### 01-concurrent-kicad-drc — done (61bd7fb)
- What exists: registry.py (CheckSpec.file_fn, @file_check, FileChecks, _outcome; run_checks joins file checks before a higher tier), pipeline.run_pipeline starts them before load_board, kicad_drc_check(path), scripts/runtimes.py t1_wall, tests/test_file_checks.py
- Next step will use: skewgate/report/baseline.py (run_keys), skewgate/report/model.py (Report, Finding), skewgate/cli.py (typer app)
- Run: uv run pytest -q tests/test_file_checks.py
- Decision: D-097; kicad.drc stays in T1 (artix t1_wall 8.9 s, was 14.2 s)
- Open/problem: DDR4 tester t1_wall 25.8 s (kicad-cli DRC 23.9 s alone); budget is for the reference board only

