# Phase 17 history

## Handoff notes

### 04-phase16-gate — done (5fd2905)
- What exists: scripts/gate_phase16.py -> evals/phase16_gate.json (t1_wall 8.9 s, threaded = sequential DRC, diff of a seeded fault, HTML verdicts, gates 5/8-15 fresh), report docs/reports/2026-12-18-phase-16-phase-end.md, docs/steps/phase-17/01-04
- Next step will use: pyproject.toml (version), CHANGELOG.md (Unreleased), tests/test_package.py, tests/data/golden/*.html, README.md
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 (about 10 min)
- Decision: D-100 (phase 17 = Review in CI)
- Open/problem: none for the owner
