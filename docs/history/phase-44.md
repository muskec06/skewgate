# Phase 44 — Release 0.9.0

## Handoff notes

### 04-phase44-gate — done (80a72ab)
- What exists: scripts/gate_phase44.py -> evals/phase44_gate.json PASS; phase-45 step files; report docs/reports/2026-12-24-phase-44-phase-end.md
- Next step will use: board/planes.py `Planes(board, nets).over(points, nets, layers)`; checks/t2/reference.py `_tracks(board)`; checks/t1/open_net.py as model of a check
- Run: python3 scripts/run_gates.py 44
- Decision: D-206 (phase 45)
- Open/problem: none

### 03-release-0-9 — done (e4d2ed0)
- What exists: version 0.9.0; a findings.json written by the code of 0.8.0 is read by diff and --previous (artix-dc-scm 9 new, 25 changed, 0 gone; zynq7035-som 196 new); package test 1 passed
- Next step will use: scripts/gate_phase41.py `release` and scripts/gate_phase43.py as models; report/board_map.py; docs/triage reasons of t2.reference_plane
- Run: uv run pytest -q -m package
- Decision: none
- Open/problem: none

### 02-board-map — done (00ef577)
- What exists: report/board_map.py `board_map(report, rows)`; report/model.py `Report.extent`; board/model.py `Board.extent()`; rows of the finding tables have ids; looked at in a browser on artix-dc-scm and hdi-fixture (the page has a light scheme only)
- Next step will use: docs/steps/phase-41/03-release-0-8.md; commit d246647 shows the files a version touches (pyproject.toml, uv.lock, CHANGELOG.md, docs/review.md, scripts/gate_phase41.py)
- Run: uv run pytest -q tests/test_board_map.py
- Decision: none
- Open/problem: marks only, no copper or part outlines

### 01-copper-in-the-gap — done (85bb405)
- What exists: checks/t2/reference.py names the copper above and below the gap; report/model.py `Finding.over`; report/causes.py counts it per cause; agrees with all 254 triage reasons
- Next step will use: report/html.py `render_html`, `_table`; report/model.py `Report`; pipeline.py `run_board`
- Run: uv run pytest -q tests/test_reference.py
- Decision: none
- Open/problem: none

## Phase 44 — Release 0.9.0

| Step | State | Commit |
| --- | --- | --- |
| [01-copper-in-the-gap](steps/phase-44/01-copper-in-the-gap.md) | done | 85bb405 |
| [02-board-map](steps/phase-44/02-board-map.md) | done | 00ef577 |
| [03-release-0-9](steps/phase-44/03-release-0-9.md) | done | e4d2ed0 |
| [04-phase44-gate](steps/phase-44/04-phase44-gate.md) | done | 80a72ab |
