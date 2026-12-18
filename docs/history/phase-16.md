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
