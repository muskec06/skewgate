# Phase 7 — Product (archived)

## Step table

| Step | State | Commit |
| --- | --- | --- |
| [01-html-report](../steps/phase-7/01-html-report.md) | done | fdb9306 |
| [02-github-action](../steps/phase-7/02-github-action.md) | done | b6c0497 |
| [03-user-docs](../steps/phase-7/03-user-docs.md) | done | 48ba130 |
| [04-packaging](../steps/phase-7/04-packaging.md) | done | e486311 |
| [05-licensing-decision](../steps/phase-7/05-licensing-decision.md) | done | 5afc4ce |
| [06-phase7-gate](../steps/phase-7/06-phase7-gate.md) | done | dad0064 |

## Handoff notes

### 03-user-docs — done (48ba130)
- What exists: README.md (install, first run), docs/constraints.md (one validated example per section), docs/rules.md (all rule ids), tests/test_docs.py
- Next step will use: pyproject.toml, rules/*.yaml (must ship as package data), `skewgate --version`
- Run: uv run pytest -q tests/test_docs.py
- Decision: none
- Open/problem: none

### 01-html-report — done (fdb9306)
- What exists: skewgate/report/html.py (`render_html(report)`), `skewgate check --html <file>`, golden tests/data/golden/bus_skewed.html
- Next step will use: `skewgate check ... --out out --html out/report.html`, exit codes 0/1/2
- Run: uv run pytest -q tests/test_report_html.py
- Decision: D-050 (self-contained stdlib HTML, no run times)
- Open/problem: none

### 02-github-action — done (b6c0497)
- What exists: action.yml (composite: setup-uv, `python -m skewgate.ci`, upload-artifact), skewgate/ci.py (`run_ci`, `main`), docs/workflows.md example
- Next step will use: README, docs/workflows.md, CLI help texts, rules/*.yaml, constraints schema for docs/constraints.md and docs/rules.md
- Run: uv run pytest -q tests/test_ci.py
- Decision: none (inputs passed through env, not interpolated into the script)
- Open/problem: action not yet run on GitHub; Marketplace publishing is the owner's call

### 04-packaging — done (e486311)
- What exists: pyproject metadata, rule packs force-included as skewgate/rules (`RULES_DIR` prefers them), tests/test_package.py (`package` marker), docs/licenses.md
- Next step will use: docs/reports/2026-12-08-licensing-options.md; LICENSE, README license section
- Run: uv run pytest -q -m package tests/test_package.py
- Decision: D-051 (packs in the wheel; package marker kept out of the fast suite)
- Open/problem: shellingham (typer dependency) is ISC: owner to confirm; 05 waits for the owner's offer decision

### 05-licensing-decision — done (5afc4ce)
- What exists: LICENSE-COMMERCIAL.md, README license section, CONTRIBUTING.md (CLA first), docs/licenses.md (ISC approved)
- Next step will use: tests/test_package.py, tests/test_report_html.py, tests/test_docs.py, tests/test_ci.py, scripts/gate_phase6.py as model
- Run: bash scripts/check.sh
- Decision: D-052 (option A: AGPL-3.0-only + commercial; CLA; shellingham ISC approved)
- Open/problem: CLA text and prices are the owner's (outside the repo)

### 06-phase7-gate — done (dad0064)
- What exists: scripts/gate_phase7.py (wheel install, HTML, docs, action) → evals/phase7_gate.json: PASS
- Next step will use: owner's choice of the next phase (proposal in docs/reports/2026-12-08-phase-7-phase-end.md)
- Run: uv run python scripts/gate_phase7.py
- Decision: none
- Open/problem: gates of phases 4-6 still open (Vivado CSV, openEMS, kicad-cli)
