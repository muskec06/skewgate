# Phase 34 — Release 0.5.0

## Handoff notes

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
