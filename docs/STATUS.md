# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-13/04-phase13-gate](steps/phase-13/04-phase13-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-11-phase-12-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate accepted, D-062), 5, 6, 7, 8, 9, 10, 11, 12

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate accepted, D-062) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | active |

## Phase 13 — Release readiness

| Step | State | Commit |
| --- | --- | --- |
| [01-user-docs](steps/phase-13/01-user-docs.md) | done | fac3d2e |
| [02-version-and-wheel](steps/phase-13/02-version-and-wheel.md) | done | 448c1ac |
| [03-ci-end-to-end](steps/phase-13/03-ci-end-to-end.md) | done | 602fb23 |
| [04-phase13-gate](steps/phase-13/04-phase13-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-ci-end-to-end — done (602fb23)
- What exists: scripts/compare_triage.py (compare(findings, rows) -> counts, problems; exit 1 on false/untriaged/missed, 2 on unreadable input), .github/workflows/ci.yml tier-3 run on the HDI fixture + comparison (1.6 s locally), tests/test_compare_triage.py, docs/workflows.md CI paragraph
- Next step will use: evals/phase{5,8,9,10,11,12}_gate.json, scripts/runtimes.py, tests/test_package.py (-m package), scripts/compare_triage.py
- Run: uv run python scripts/compare_triage.py out/hdi/findings.json docs/triage/hdi-fixture.yaml
- Open/problem: workflow checked as YAML only (no actionlint here); first GitHub run shows the result

### 02-version-and-wheel — done (448c1ac)
- What exists: pyproject version 0.1.0, CHANGELOG.md (phases 0-13 with decision ranges, also in the sdist), tests/test_package.py (markers package + slow: wheel with rule packs and crosstalk_table.py, fresh venv, `--version`, tiers 1-3 on a copied HDI fixture, seeded-fault rules present), golden files at 0.1.0
- Next step will use: .github/workflows, action.yml, docs/triage/hdi-fixture.yaml, scripts/triage tooling used by the gates
- Run: uv run pytest -q -m package
- Decision: D-081

### 01-user-docs — done (fac3d2e)
- What exists: docs/t3.md (T3 kinds with measured value, limit, reference, not modelled; budget per kind; calibrated screen and --check; evals/runtimes.json fields), README tier table and docs/workflows.md tier 3 row updated, links to docs/t3.md
- Next step will use: pyproject.toml version, skewgate/__init__ version, CHANGELOG.md from docs/history/phase-*.md
- Run: bash scripts/check.sh
- Open/problem: owner answer on D-079 (kicad-cli DRC inside the T1 budget or moved to T2) still open
