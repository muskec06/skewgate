# Phase 33 — Rules in KiCad

## Handoff notes

### 01-kicad-10 — done (c5bbef3)
- What exists: scripts/install_tools.sh (KiCad 10.0.9, replaces 9), scripts/fetch_boards.sh (copies .kicad_dru), scripts/setup.sh (warns below 10), kicad.drc limit 300 s; comparison in docs/triage/kicad-10.md
- Next step will use: skewgate/constraints/kicad_pro.py, tests/kicad_probe.py, boards/zynq7035-som/XC7Z035.kicad_pro + .kicad_dru (profiles and rules in ps that act)
- Run: uv run pytest -q -m "kicad and not slow and not package" (12 pass, no skip; about 4 min, run tests/test_reader_equivalence.py by board in parallel)
- Decision: D-164
- Open/problem: 50 diff_pair_gap warnings on zynq7035-som not reviewed one by one
