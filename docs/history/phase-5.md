# Phase 5 — T3 + DDR4 (archived; gate open, D-046)

## Step table

| Step | State | Commit |
| --- | --- | --- |
| [01-openems-wrapper](../steps/phase-5/01-openems-wrapper.md) | partial | 480c827 |
| [02-net-selection](../steps/phase-5/02-net-selection.md) | done | 062ad1c |
| [03-ddr4-rule-pack](../steps/phase-5/03-ddr4-rule-pack.md) | done | 3644f7f |
| [04-ddr4-board](../steps/phase-5/04-ddr4-board.md) | done | 835046e |
| [05-phase5-gate](../steps/phase-5/05-phase5-gate.md) | partial | 96038a2 |

Carried over from phase 4 (D-041): when the owner supplies `pkg_delays.csv`, finish
[02b-package-delays](../steps/phase-4/02b-package-delays.md) and re-run `scripts/gate_phase4.py`.

## Handoff notes

### 02-net-selection — done (062ad1c)
- What exists: skewgate/sim/select.py (`select_sections`, `Section`, impedance/crosstalk/via_stub candidates), skewgate/checks/t3/field_solve.py (`t3.field_solve`), schema `T3Budget` (`spec.t3`)
- Next step will use: rules/ddr3.yaml as the model for rules/ddr4.yaml, `packs.derive_groups`, tests/test_packs.py patterns
- Run: uv run pytest -q tests/test_t3_select.py
- Decision: D-043 (closed-form ranking, one section per kind and net, budget)
- Open/problem: only outer-layer impedance is solved; on the reference board T3 is skipped (no openEMS here) and lists DDR3_A0, A1, A10, A11, A12

### 01-openems-wrapper — partial (480c827)
- What exists: skewgate/sim/openems.py (`Microstrip` + `.z0`, `microstrip_from_board`, `mesh`, `build_xml`, `run`, `read_probe`, `dft`, `s11`, `find_openems`, `OpenEmsError`), `StackupDelays.outer_dielectric`
- Next step will use: `run(ms, f_max, load_r, work)` → `SimResult(freqs, z_in, seconds)`, `find_openems()` for skipping T3
- Run: uv run pytest -q tests/test_openems.py  (slow: -m slow, needs openEMS)
- Decision: D-042 (XML + probe files, subprocess only)
- Open/problem: openEMS not installable here (not in apt); the XML layout follows openEMS docs but has never run
- Left: run `pytest -m slow tests/test_openems.py` where openEMS is installed; fix XML details if openEMS rejects it

### 03-ddr4-rule-pack — done (3644f7f)
- What exists: rules/ddr4.yaml (UG583 DDR4, unverified: dq_lane 5 ps, addr_cmd 8 ps, pairs 1 ps, 40/80 ohm), tests/test_packs.py `test_ddr4_derivation`
- Next step will use: `includes: [ddr4]`, `prefixes: {ddr4: <prefix>}`, `endpoints` as on artix-dc-scm
- Run: uv run pytest -q tests/test_packs.py
- Decision: D-044 (one endpoint pair for fly-by; _T/_C not pair-checked; ALERT_N/RESET_N untimed)
- Open/problem: board candidates checked for 04: data-center-dram-tester (12 Cu, DDR4 RDIMM, Apache-2.0, KiCad 7 file) and kintex-410t-devboard (10 Cu, DDR3L, Apache-2.0, KiCad 9)

### 04-ddr4-board — done (835046e)
- What exists: boards/data-center-dram-tester/constraints.yaml, docs/triage/data-center-dram-tester.{md,yaml} (47 true, 1 undecided), KiCad 7 reading, `FpgaSpec.die_length_ps_per_mm`
- Next step will use: `scripts/gate_phase4.py` as the model for gate_phase5; triage yaml; `select_sections`, `openems.run`
- Run: uv run skewgate check boards/data-center-dram-tester/data-center-rdimm-ddr4-tester.kicad_pcb --tier 3 --constraints boards/data-center-dram-tester/constraints.yaml
- Decision: D-045 (KiCad 7 files; die length x ps/mm as package delay)
- Open/problem: times T1 6.5 s, T1+T2 30 s, T3 skipped (no openEMS); 1V0_SYS open net needs kicad-cli DRC

### 05-phase5-gate — partial (96038a2)
- What exists: scripts/gate_phase5.py (openEMS validation, T1-T3 on the DDR4 board, triage, crosstalk vs solved) → evals/phase5_gate.json
- Next step will use: phase-6/01: the board model in skewgate/board/model.py and the loader pattern of skewgate/board/load.py
- Run: uv run python scripts/gate_phase5.py  (needs bash scripts/fetch_boards.sh)
- Decision: D-046 (phase 5 closed with its gate open: no openEMS here)
- Open/problem: FAIL here: openEMS validation not run, t3.field_solve skipped; T3 solves no coupled pairs yet; source build of openEMS was not allowed in this session
- Left: run the gate where openEMS is installed; add coupled-pair solving for the crosstalk comparison
