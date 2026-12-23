# Phase 34 — Release 0.5.0

## Handoff notes

### 04-phase34-gate — done (7d66ec6)
- What exists: scripts/gate_phase34.py (release, documents, rule_tests, trial, times, verdicts, gates) -> evals/phase34_gate.json PASS; phase-35 step files; report docs/reports/2026-12-23-phase-34-phase-end.md
- Next step will use: scripts/fetch_boards.sh, boards/README.md, `skewgate constraints init`, docs/triage/zynq7035-som.md as the model (same FPGA family)
- Run: cd scripts && uv run python3 gate_phase34.py
- Decision: D-171 (phase 35 = field validation II)
- Open/problem: none new

### 03-release-0-5 — done (cf8ad7c)
- What exists: version 0.5.0 (pyproject, uv.lock, goldens, docs/review.md); CHANGELOG "0.5.0", behaviour changes first; a findings.json of the 0.4.0 code (butterstick, T1) reads in `diff` and `--previous`; the commands of docs/workflows.md ran on hdi-fixture (KiCad and IPC-2581)
- Next step will use: scripts/gate_phase31.py (release, documents) and gate_phase32.py (trial) as models, scripts/run_gates.py 5 8..33 (about 95 min, gate 19 alone 42)
- Run: uv run pytest -q -m package
- Open/problem: no git tag set and nothing uploaded (D-093)

### 02-three-pad-nets — done (5a7b2f4)
- What exists: board/length.py route_times (times from every pad, up to MAX_ROUTE_PADS); checks/t2/crosstalk.py Piece.arrival[driver][pad], add_up (largest over drivers and pads); trial of 172 nets in docs/triage/pack-sources.md: butterstick solve median 24.5 -> 17.9 %
- Next step will use: pyproject.toml version, CHANGELOG "Unreleased", goldens and docs/review.md, docs/quickstart.md, docs/workflows.md
- Run: uv run pytest -q tests/test_crosstalk_route.py
- Decision: D-170 (pieces of the other branch stay in the sum, against the step text)
- Open/problem: noise at two ends is still added, so a net with pieces on different branches can come out up to twice too high

### 01-package-data-in-rules — done (1d9d91a)
- What exists: checks/t1/kicad_skew.py skew_sets (SkewSet.package: file absent or delay not on the pads), used by emit_kicad_dru and emit_altium_rul(sets=); board/load.py _class_ranks; kicad_pro.py _prioritize (also ahead of classes without a priority and in old projects); tests/test_net_class.py
- Next step will use: checks/t2/crosstalk.py (Coupling.pieces, _Routes), board/length.py `runs`, sim/select.py crosstalk_candidates, trial table in docs/triage/pack-sources.md
- Run: uv run pytest -q tests/test_net_class.py tests/test_kicad_skew.py
- Decision: D-169
- Open/problem: no finding and no net class changes on the six boards; Altium files of artix-dc-scm (6 rules) and data-center-dram-tester (29) now hold none, as they judged lengths without the package delay

## Phase 34 — Release 0.5.0

| Step | State | Commit |
| --- | --- | --- |
| [01-package-data-in-rules](steps/phase-34/01-package-data-in-rules.md) | done | 1d9d91a |
| [02-three-pad-nets](steps/phase-34/02-three-pad-nets.md) | done | 5a7b2f4 |
| [03-release-0-5](steps/phase-34/03-release-0-5.md) | done | cf8ad7c |
| [04-phase34-gate](steps/phase-34/04-phase34-gate.md) | done | 7d66ec6; gate PASS; gates 5, 8-33 fresh |
