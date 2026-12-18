# Phase 16 history

## Phase 16 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-concurrent-kicad-drc](steps/phase-16/01-concurrent-kicad-drc.md) | done | t1_wall 8.9 s (was 14.2 s) |
| [02-findings-diff](steps/phase-16/02-findings-diff.md) | done | |
| [03-html-verdicts](steps/phase-16/03-html-verdicts.md) | done | |
| [04-phase16-gate](steps/phase-16/04-phase16-gate.md) | done | 5fd2905 |

## Handoff notes

### phase-4/02b-package-delays (owner file) — done (1769861)
- What exists: boards/artix-dc-scm/constraints.yaml fpga block (pkg_delays.csv, not in git), skew.py missing_package_files (absent file -> note, no failure), gate_phase4.py requires the file, triage 33 undecided -> 36 true
- Next step will use: skewgate/checks/registry.py (run_checks) for phase-16/01
- Run: uv run python scripts/gate_phase4.py
- Decision: D-096 (replaces D-095)
- Open/problem: package delay does not offset board lengths: DQ skew 6.7-45 ps vs 5 ps, ADDR 27-84 ps vs 25 ps; DRAM-side package delay still unknown

### 01-concurrent-kicad-drc — done (61bd7fb)
- What exists: registry.py (CheckSpec.file_fn, @file_check, FileChecks, _outcome; run_checks joins file checks before a higher tier), pipeline.run_pipeline starts them before load_board, kicad_drc_check(path), scripts/runtimes.py t1_wall, tests/test_file_checks.py
- Next step will use: skewgate/report/baseline.py (run_keys), skewgate/report/model.py (Report, Finding), skewgate/cli.py (typer app)
- Run: uv run pytest -q tests/test_file_checks.py
- Decision: D-097; kicad.drc stays in T1 (artix t1_wall 8.9 s, was 14.2 s)
- Open/problem: DDR4 tester t1_wall 25.8 s (kicad-cli DRC 23.9 s alone); budget is for the reference board only

### 02-findings-diff — done (4d1c017)
- What exists: skewgate/report/diff.py (diff_reports -> FindingsDiff, lines, markdown, CHANGE_FRACTION 0.01), cli.py `diff` command and _load_report, tests/test_findings_diff.py, docs/workflows.md "Review a board change"
- Next step will use: skewgate/report/html.py (HTML report), skewgate/report/baseline.py (load_triage), cli.py check --baseline
- Run: uv run skewgate diff old/findings.json out/findings.json --out out/diff.md
- Decision: D-098
- Open/problem: none

### 03-html-verdicts — done (179db53)
- What exists: report/html.py render_html(report, triage, previous) (_verdict, verdict/change columns, review header lines), cli `check --previous`, ci.py/action.yml `previous`, goldens bus_skewed_baseline.html and bus_skewed_previous.html, baseline.load_triage accepts YAML booleans
- Next step will use: scripts/gate_phase15.py as template, scripts/run_gates.py, evals/runtimes.json (t1_wall), tests/test_file_checks.py, tests/test_findings_diff.py, tests/test_report_html.py
- Run: uv run pytest -q tests/test_report_html.py
- Decision: D-099
- Open/problem: none

### 04-phase16-gate — done (5fd2905)
- What exists: scripts/gate_phase16.py -> evals/phase16_gate.json (t1_wall 8.9 s, threaded = sequential DRC, diff of a seeded fault, HTML verdicts, gates 5/8-15 fresh), report docs/reports/2026-12-18-phase-16-phase-end.md, docs/steps/phase-17/01-04
- Next step will use: pyproject.toml (version), CHANGELOG.md (Unreleased), tests/test_package.py, tests/data/golden/*.html, README.md
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 (about 10 min)
- Decision: D-100 (phase 17 = Review in CI)
- Open/problem: none for the owner
