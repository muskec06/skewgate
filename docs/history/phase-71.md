# Phase 71 — First processor family: STM32MP

## Handoff notes

### 06-phase71-gate — done (48550db)
- What exists: scripts/gate_phase71.py (`limits`, `package`, `parts`, `as_before`) -> evals/phase71_gate.json PASS; checks/t1/skew.py `_as_pairs`, `Member.pair_mm`; phase report
- Next step will use: the owner's choice; `as_before` as the way to hold a board run against the code of an older version from git
- Run: python3 scripts/run_gates.py 71
- Decision: D-299 (a pair counts as the mean of P and N where limits are lengths; found while the gate was written, 0.27.0 was judged net by net)
- Open/problem: no phase 72 is written. ST's package lengths: st.com still does not answer (2026-12-27), terms unread. KiCad and Altium rules hold each net of a pair by itself

### 05-release-0270 — done (702daeb)
- What exists: version 0.27.0, CHANGELOG, tests/data/findings-0.26.0.json (written by the code of 1b1f0a5 on flyby-fixture, tier 2)
- Next step will use: scripts/gate_phase70.py as the pattern (VERSION, old report 0.26.0); gate 71 step file
- Run: uv run pytest -q -m package; uv run pytest -q tests/test_findings_diff.py
- Decision: none
- Open/problem: tier 1 and 2 of 247 public files against 0.26.0: 25 differ (14 STM32MP, 11 with open memory nets); t1.skew no longer fails as a whole on one board with an open clock

### 04-stm32mp-boards — done (ef9f122)
- What exists: checks/t1/skew.py `_members(..., left)`, `NetLength.through`; `Group.with_package` (rules/stm32mp*.yaml); init writes the memory's supply as a reference with an ST pack; tests in test_length_limits.py, test_stm32mp_packs.py
- Next step will use: the counts in docs/triage/pack-sources.md "What 71/04 found" for the changelog; reports of partly routed boards of every maker change (D-296)
- Run: uv run pytest -q tests/test_length_limits.py tests/test_stm32mp_packs.py
- Decision: D-296 (nets not routed through), D-297 (package missing: warnings), D-298 (supply plane)
- Open/problem: ST's zips with the package lengths: site down, terms unread, nothing downloaded; ask the owner at the gate. 247 public files: 23 differ, all by D-296/D-297; repo boards equal

### 03-stm32mp-packs — done (2cb86ce)
- What exists: rules/stm32mp1-ddr3.yaml, stm32mp2-{ddr3,ddr4,lpddr4}.yaml, stm32mp21-{ddr3,ddr4,lpddr4}.yaml; constraints/init.py families stm32mp1, stm32mp2, stm32mp21 (`Family.processor`, `_memory_owner`); `DeviceRow.addr_cmd_lag`; min/max_delay take lengths (CLK 120 mm)
- Next step will use: `skewgate constraints init` on the ST boards; of 131 public KiCad boards only the 8 files with an STM32MP changed (9 repo boards: findings equal)
- Run: uv run pytest -q tests/test_stm32mp_packs.py
- Decision: D-295 (addresses behind the clock; an FPGA that has the memory comes first)
- Open/problem: a board without a stackup skips t1.skew though its limits are in mm (71/04); not checked, said in the packs: second memory against the first, layers, S-3S

### 02-limits-in-length — done (3eb4c8b)
- What exists: constraints/schema.py `Match` (max_skew, min/max_clock_lag in ps or mm), `Group.match_unit`; checks/t1/skew.py `Member.value(unit)`, `unit_of`; method `routed-length`; `DeviceRow.unit` (written only when mm)
- Next step will use: `max_skew: 40 mil`, `max_clock_lag: 590 mil` in rules/stm32mp*.yaml; one group holds one unit
- Run: uv run pytest -q tests/test_length_limits.py (45 kicad tests now: KiCad holds a rule in mm without a tuning profile and counts the die length)
- Decision: pydantic >= 2.12 (`exclude_if`), so that reports in ps are the same byte for byte (nine boards: findings, DRU and RUL equal)
- Open/problem: ST's "CLK at most 12 cm" and "second memory against the first" have no field: max_delay is a delay; notes in the packs, or a max_length, is for 71/03 to choose

### 01-processor-sources — done (1a315fe)
- What exists: docs/triage/pack-sources.md "Processors (phase-71/01)" with ST's numbers; step files of phase 71
- Next step will use: constraints/schema.py `max_skew`, `min_clock_lag`, `max_clock_lag` (`Delay` only today); checks/t1/skew.py `skew`, `_skew_margin`, `Member.ps_per_mm`; `Pad.die_length`
- Run: grep -n "Processors (phase-71" -A 30 docs/triage/pack-sources.md
- Decision: D-293 (STM32MP, one family), D-294 (limits given as a length are judged as lengths)
- Open/problem: lengths inside ST's packages are in Excel files of ST's example zips; terms of use not looked at (71/04). One of the four routed boards stores die lengths (32 pads)

## Phase 71 — First processor family: STM32MP

| Step | State | Commit |
| --- | --- | --- |
| [01-processor-sources](steps/phase-71/01-processor-sources.md) | done | 1a315fe |
| [02-limits-in-length](steps/phase-71/02-limits-in-length.md) | done | 3eb4c8b |
| [03-stm32mp-packs](steps/phase-71/03-stm32mp-packs.md) | done | 2cb86ce |
| [04-stm32mp-boards](steps/phase-71/04-stm32mp-boards.md) | done | ef9f122 |
| [05-release-0270](steps/phase-71/05-release-0270.md) | done | 702daeb |
| [06-phase71-gate](steps/phase-71/06-phase71-gate.md) | done | 48550db |
