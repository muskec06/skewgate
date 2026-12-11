# Phase 13 history

## Phase 13 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-user-docs | done | fac3d2e |
| 02-version-and-wheel | done | 448c1ac |
| 03-ci-end-to-end | done | 602fb23 |
| 04-phase13-gate | done (gate PASS) | af8cd32 |

## Handoff notes

### 01-user-docs — done (fac3d2e)
- What exists: docs/t3.md (T3 kinds with measured value, limit, reference, not modelled; budget per kind; calibrated screen and --check; evals/runtimes.json fields), README tier table and docs/workflows.md tier 3 row updated, links to docs/t3.md
- Next step will use: pyproject.toml version, skewgate/__init__ version, CHANGELOG.md from docs/history/phase-*.md
- Run: bash scripts/check.sh
- Open/problem: owner answer on D-079 (kicad-cli DRC inside the T1 budget or moved to T2) still open

### 02-version-and-wheel — done (448c1ac)
- What exists: pyproject version 0.1.0, CHANGELOG.md (phases 0-13 with decision ranges, also in the sdist), tests/test_package.py (markers package + slow: wheel with rule packs and crosstalk_table.py, fresh venv, `--version`, tiers 1-3 on a copied HDI fixture, seeded-fault rules present), golden files at 0.1.0
- Next step will use: .github/workflows, action.yml, docs/triage/hdi-fixture.yaml, scripts/triage tooling used by the gates
- Run: uv run pytest -q -m package
- Decision: D-081

### 03-ci-end-to-end — done (602fb23)
- What exists: scripts/compare_triage.py (compare(findings, rows) -> counts, problems; exit 1 on false/untriaged/missed, 2 on unreadable input), .github/workflows/ci.yml tier-3 run on the HDI fixture + comparison (1.6 s locally), tests/test_compare_triage.py, docs/workflows.md CI paragraph
- Next step will use: evals/phase{5,8,9,10,11,12}_gate.json, scripts/runtimes.py, tests/test_package.py (-m package), scripts/compare_triage.py
- Run: uv run python scripts/compare_triage.py out/hdi/findings.json docs/triage/hdi-fixture.yaml
- Open/problem: workflow checked as YAML only (no actionlint here); first GitHub run shows the result

### 04-phase13-gate — done (af8cd32)
- What exists: scripts/gate_phase13.py -> evals/phase13_gate.json (docs name all T3 kinds, version 0.1.0 + CHANGELOG + CLI, wheel test, CI comparison on the HDI fixture, gates 5/8-12 reused per D-082), report docs/reports/2026-12-11-phase-13-phase-end.md, docs/steps/phase-14/01-04
- Next step will use: skewgate/sim/coupled.py (CoupledLine, solve_extrapolated), skewgate/sim/select.py (impedance sections, microstrip_from_board), skewgate/checks/t3/field_solve.py (_solvable, _solve)
- Run: uv run python scripts/gate_phase13.py
- Decision: D-082 (reuse earlier gate results only with unchanged code), D-083 (phase 14 = Coverage II)
- Open/problem: owner decisions on publishing and D-079; Vivado pkg_delays.csv (D-062)
