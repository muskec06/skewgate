# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-7/05-licensing-decision — waiting for the owner (options: docs/reports/2026-12-08-licensing-options.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-7-interim.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041), 5 (gate open, D-046), 6 (gate open, D-049)

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | done (gate open) |
| 6 | ECAD interop | 5 | done (gate open) |
| 7 | Product | 6 | active |

## Phase 7 — Product

| Step | State | Commit |
| --- | --- | --- |
| [01-html-report](steps/phase-7/01-html-report.md) | done | fdb9306 |
| [02-github-action](steps/phase-7/02-github-action.md) | done | b6c0497 |
| [03-user-docs](steps/phase-7/03-user-docs.md) | done | 48ba130 |
| [04-packaging](steps/phase-7/04-packaging.md) | done | e486311 |
| [05-licensing-decision](steps/phase-7/05-licensing-decision.md) | partial (awaiting owner) | |
| [06-phase7-gate](steps/phase-7/06-phase7-gate.md) | pending | |

Carried over (gates open): phase 6 (D-049) reader equivalence needs kicad-cli; phase 5 (D-046) T3
needs openEMS (also finish phase-5/01 slow validation); phase 4 (D-041) needs the owner's Vivado
`pkg_delays.csv` for [02b-package-delays](steps/phase-4/02b-package-delays.md).
Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 04-packaging — done (e486311)
- What exists: pyproject metadata, rule packs force-included as skewgate/rules (`RULES_DIR` prefers them), tests/test_package.py (`package` marker), docs/licenses.md
- Next step will use: docs/reports/2026-12-08-licensing-options.md; LICENSE, README license section
- Run: uv run pytest -q -m package tests/test_package.py
- Decision: D-051 (packs in the wheel; package marker kept out of the fast suite)
- Open/problem: shellingham (typer dependency) is ISC: owner to confirm; 05 waits for the owner's offer decision

### 03-user-docs — done (48ba130)
- What exists: README.md (install, first run), docs/constraints.md (one validated example per section), docs/rules.md (all rule ids), tests/test_docs.py
- Next step will use: pyproject.toml, rules/*.yaml (must ship as package data), `skewgate --version`
- Run: uv run pytest -q tests/test_docs.py
- Decision: none
- Open/problem: none

### 02-github-action — done (b6c0497)
- What exists: action.yml (composite: setup-uv, `python -m skewgate.ci`, upload-artifact), skewgate/ci.py (`run_ci`, `main`), docs/workflows.md example
- Next step will use: README, docs/workflows.md, CLI help texts, rules/*.yaml, constraints schema for docs/constraints.md and docs/rules.md
- Run: uv run pytest -q tests/test_ci.py
- Decision: none (inputs passed through env, not interpolated into the script)
- Open/problem: action not yet run on GitHub; Marketplace publishing is the owner's call
