# Phase 28 history

## Handoff notes

### 04-phase28-gate — done (03a53eb)
- What exists: scripts/gate_phase28.py (naming, dimm, verdicts, gates) -> evals/phase28_gate.json PASS; phase-29 step files; report docs/reports/2026-12-22-phase-28-phase-end.md
- Next step will use: skewgate/sim/coupled.py (CoupledLine, CoupledResult, solve_extrapolated; no mask today), StackupDelays (board/delay.py), the F.Mask/B.Mask rows of Board.stackup
- Run: cd scripts && uv run python3 gate_phase28.py
- Decision: D-148 (kicad.drc is a tier-2 check, owner's choice); D-149 (phase 29 = outer-layer delay)
- Open/problem: step 29/02 must keep the solve out of the T1 hot path (T1 is own checks only now)

### 03-zynq-verdicts — done (5531eaf)
- What exists: length.py build_length_graph `late` joins (no shortcut through overlapping copper), test_overlapping_meander_is_no_shortcut; docs/triage/zynq7035-som.md "Where the spread came from"
- Next step will use: scripts/gate_phase27.py as the model for gate_phase28.py; docs/triage/zynq7035-som.yaml (6 true, 8 undecided); artix-dc-scm now has 63 findings
- Run: uv run pytest -q tests/test_length_delay.py tests/test_zynq7035_som.py
- Decision: D-147
- Open/problem: outer-layer speed ignores solder mask and pair coupling: CK on zynq7035-som is 5.94 ps/mm here, about 5.70 solved, 5.97 in the designer's profile; this alone keeps 7 skew findings undecided (candidate for phase 29). C111.1 needs a look in KiCad 10

### 02-dimm-windows — done (3318c26)
- What exists: ConstraintSet.topology, PackFile.topologies/for_topology (schema.py), rules/ddr3+ddr4.yaml `topologies.dimm`, init _is_dimm, compare "topology" line, data-center-dram-tester on `topology: {ddr4: dimm}`
- Next step will use: docs/triage/zynq7035-som.md/.yaml (14 undecided), board/length.py net_lengths, Pad.die_delay
- Run: uv run pytest -q tests/test_packs.py -k dimm
- Decision: D-146 (ddr3 DIMM: lag reported, no limit)
- Open/problem: DIMM impedance (UG583 Table 38: DQS 66 ohm vs 76 in the pack) not swapped, it would change T3 findings; init on multi-bus boards does not look for a DIMM socket

### 01-tc-pair-names — done (27daacd)
- What exists: skewgate/constraints/pairs.py (PAIR_SUFFIXES, pair_names, find_pair, is_net_or_pair, complement, same_pair), used by packs, init, t1.skew, spacing, crosstalk, sim/select, eval/seed
- Next step will use: rules/ddr4.yaml and ddr3.yaml dqs_pair templates, packs.resolve/derive_groups, ConstraintSet (schema.py) for the topology choice, docs/triage/data-center-dram-tester.yaml (16 clock_lag rows)
- Run: uv run pytest -q tests/test_skew.py
- Decision: D-145
- Open/problem: ddr3-family pack regexes match only `_P`/`_N`; no committed board uses `_T`/`_C`, proven on a builder board

## Phase 28 — DIMM and naming

| Step | State | Commit |
| --- | --- | --- |
| [01-tc-pair-names](steps/phase-28/01-tc-pair-names.md) | done | `_T`/`_C` judged as `_P`/`_N`; board findings unchanged |
| [02-dimm-windows](steps/phase-28/02-dimm-windows.md) | done | `topology: dimm`; ddr4 +/-150 ps at the socket; 16 findings re-triaged true |
| [03-zynq-verdicts](steps/phase-28/03-zynq-verdicts.md) | done | length fix (overlapping arcs); 14 findings: 6 true, 8 undecided with the reason |
| [04-phase28-gate](steps/phase-28/04-phase28-gate.md) | done | gate PASS; gates 5, 8-27 fresh; kicad.drc to tier 2 |
