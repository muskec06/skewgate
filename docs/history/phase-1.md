# Phase 1 — T1 fast checks (history)

## Old handoff notes

### 01-kicad-drc — done (8fcef96)
- What exists: skewgate/board/kicad_drc.py (`run_drc`, `parse_drc`, `find_kicad_cli`, `DrcViolation` with parsed limit/measured), skewgate/checks/t1/kicad_drc.py (`@check("kicad.drc", 1)`, `to_findings`), `Board.source`, tests/data/drc_sample.json, tests/test_kicad_drc.py (fake kicad-cli scripts)
- Next step will use: register new t1 checks by importing them in skewgate/checks/t1/__init__.py; `Board.pads`, `Board.segments`, `Board.vias`, `Board.zones`
- Run: uv run pytest -q tests/test_kicad_drc.py
- Decision: D-020 (tool + DRC JSON live in board/), D-021 (missing tool = skipped, broken run = failed)
- Open/problem: DRC JSON sample is hand-written from the KiCad schema; real-tool test is `kicad`-marked and has not run here
