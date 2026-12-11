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
