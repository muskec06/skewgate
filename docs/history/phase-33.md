# Phase 33 — Rules in KiCad

## Handoff notes

### 04-phase33-gate — done (011d8e0)
- What exists: scripts/gate_phase33.py (agreement, rule_tests, times, verdicts, gates) -> evals/phase33_gate.json PASS; phase-34 step files; report docs/reports/2026-12-23-phase-33-phase-end.md
- Next step will use: cli.py `_emit_input`, constraints/kicad_dru.py SkewSet and _why_not, checks/t1/kicad_skew.py skew_sets, the board reader's class patterns (D-165)
- Run: cd scripts && uv run python3 gate_phase33.py
- Decision: D-168 (phase 34 = release 0.5.0)
- Open/problem: `emit-kicad --board` ignores a missing package_delays file without a word (34/01)

### 03b-pad-entry — done (d76d580)
- What exists: board/length.py build_length_graph (`in_pads`); tests/test_length_delay.py PAD_ENTRY, with KiCad's lengths
- Findings: 193 on six boards (195 before): t1.pair_skew CK0 and CK1 on butterstick had verdict true and were false alarms; tester values moved up to 5.6 ps, the same findings remain
- Next step will use: checks/t1/kicad_skew.py skew_sets; gates that pin values (25, 27, 28) may need the new numbers, look at the cause first
- Run: uv run pytest -q tests/test_length_delay.py
- Decision: D-167
- Open/problem: against KiCad, 80 lane nets of zynq7035-som agree to 0.004 ps (median), at most 1.4 ps, all of the largest on DQS pairs (one pair speed in KiCad)

### 03-skew-rules — done (5eb8cbd)
- What exists: checks/t1/kicad_skew.py skew_sets(board, constraints), constraints/kicad_dru.py SkewSet, _why_not; tests/test_kicad_skew.py. Rules from packs: zynq7035-som 8, flyby 4, hdi 1; artix-dc-scm and tester 0 (package delay not on the pads), butterstick 0 (three pads)
- Next step will use: board/length.py build_length_graph, the `inside` branch (track end in a pad); measured numbers are in the step file
- Run: uv run pytest -q tests/test_kicad_skew.py
- Decision: D-166
- Open/problem: on zynq7035-som 80 lane nets agree with KiCad to 0.004 ps (median), but four differ by 2.2 to 2.9 ps: a fault in our length, step 33/03b (added before the gate)

### 02-tuning-profiles — done (4dce5ee)
- What exists: constraints/kicad_pro.py (_kicad_profile, _blocked, _apply_profiles, _prioritize); tests/test_kicad_pro.py with `_measured(board, nets)` = the delays KiCad prints; KiCad and skewgate within 0.21 ps on 20 artix-dc-scm nets
- Next step will use: constraints/kicad_dru.py (group section, comments), `_measured`, build_patch/apply_patch, tests/fixtures/boards.py bus_skewed
- Run: uv run pytest -q tests/test_kicad_pro.py
- Decision: D-165
- Open/problem: a test project needs net_settings.meta.version 5 (or no meta), else KiCad drops the profiles

### 01-kicad-10 — done (c5bbef3)
- What exists: scripts/install_tools.sh (KiCad 10.0.9, replaces 9), scripts/fetch_boards.sh (copies .kicad_dru), scripts/setup.sh (warns below 10), kicad.drc limit 300 s; comparison in docs/triage/kicad-10.md
- Next step will use: skewgate/constraints/kicad_pro.py, tests/kicad_probe.py, boards/zynq7035-som/XC7Z035.kicad_pro + .kicad_dru (profiles and rules in ps that act)
- Run: uv run pytest -q -m "kicad and not slow and not package" (12 pass, no skip; about 4 min, run tests/test_reader_equivalence.py by board in parallel)
- Decision: D-164
- Open/problem: 50 diff_pair_gap warnings on zynq7035-som not reviewed one by one

## Phase 33 — Rules in KiCad

| Step | State | Commit |
| --- | --- | --- |
| [01-kicad-10](steps/phase-33/01-kicad-10.md) | done | c5bbef3 |
| [02-tuning-profiles](steps/phase-33/02-tuning-profiles.md) | done | 4dce5ee |
| [03-skew-rules](steps/phase-33/03-skew-rules.md) | done | 5eb8cbd |
| [03b-pad-entry](steps/phase-33/03b-pad-entry.md) | done | d76d580 |
| [04-phase33-gate](steps/phase-33/04-phase33-gate.md) | done | 011d8e0; gate PASS; gates 5, 8-32 fresh |
