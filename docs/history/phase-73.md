# Phase 73 — The right limits

| Step | State | Commit |
| --- | --- | --- |
| [01-memory-owner](../steps/phase-73/01-memory-owner.md) | done | 7a4e726 |
| [02-lpddr5-sources](../steps/phase-73/02-lpddr5-sources.md) | done | 30244b5 |
| [03a-lpddr5-pack](../steps/phase-73/03a-lpddr5-pack.md) | done | 0f6adee |
| [03b-ddr5-pack](../steps/phase-73/03b-ddr5-pack.md) | done | 74e72ae |
| [04-release-0290](../steps/phase-73/04-release-0290.md) | done | 8b184e7 |
| [05-phase73-gate](../steps/phase-73/05-phase73-gate.md) | done | 872b7b2 |

## Handoff notes

### 03-design-history — done (068f481)
- What exists: the table of 13 layouts and the list of 8 points for step 04 in docs/triage/pilot-marble.md; no code changed
- Next step will use: points 1 to 8 there; report/summary head and exit code, init notes, checks/t2/impedance.py, board/kicad_drc.py (`--severity-all` brings exclusions), report/baseline.py. Split into 04a (1 to 4) and 04b (5 to 8, release 0.30.0)
- Run: kicad-cli pcb upgrade <file of KiCad 5>, then init and check --tier 1
- Decision: none
- Open/problem: a file without a stackup gives "0 error" while the skew check did not run, so an old board looks clean

### 02-first-report — done (68d3eb1)
- What exists: constraints/init.py `_other_sheets` (one bus over several sheets, through `names`), `_wide_part` (DIMM socket by its data nets); verdicts in docs/triage/pilot-marble.md
- Next step will use: the layouts of 2020-05-22 to 2020-06-26 and the tags v1.0 to v1.4.4 of the Marble repository; `--baseline`
- Run: uv run pytest -q tests/test_split_sheets.py
- Decision: D-309
- Open/problem: 38 skew findings on Marble need Vivado's package file for xc7k160tffg676-2, asked from the owner; six points for step 04 in the triage page

### 01-pilot-board — done (c51bd98)
- What exists: docs/triage/pilot-marble.md with the choice and the first run of 0.29.0; the steps of phase 74
- Next step will use: init on a bus over two sheets (constraints/init.py `buses`, `_dq_prefixes`; packs.py `derive_groups`), `_is_module` for DDR3
- Run: git clone https://github.com/BerkeleyLab/Marble (tag v1.4.4), then `skewgate constraints init design/Marble.kicad_pcb --out <file>`
- Decision: D-308
- Open/problem: no byte was compared with its strobe, because the bus lies on two sheets; the findings of the first run are not judged yet

### 05-phase73-gate — done (872b7b2)
- What exists: scripts/gate_phase73.py (`owners`, `limits`, `package`, `as_before`) -> evals/phase73_gate.json PASS; init `_reach`; phase report
- Next step will use: the owner's choice; add 73 to `EARLY` in scripts/run_gates.py (at most 9 entries) when a phase 74 starts
- Run: python3 scripts/run_gates.py 73
- Decision: none
- Open/problem: the gate found that a known part beside the memory still gave its limits when series resistors stood between the memory and nets with other names; fixed in this step, inside 0.29.0. On such a board init still takes the resistors for the memory in `endpoints` and says that address nets reach no DRAM. A first chain failed because the machine stood still for minutes during a DRC; run again from an empty cache

### 04-release-0290 — done (8b184e7)
- What exists: version 0.29.0, CHANGELOG, tests/data/findings-0.28.0.json (flyby-fixture, written by the code of da06657)
- Next step will use: scripts/gate_phase72.py as the pattern, gate_phase71 `same_as(commit, fields)` with da06657, gate_phase58 `release`, `old_report`
- Run: uv run pytest -q -m package
- Decision: none
- Open/problem: tier 1 and 2 reports of the 9 repo boards equal those of 0.28.0; tier 1 of 247 public files differs in 4, all explained (CHANGELOG)

### 03b-ddr5-pack — done (74e72ae)
- What exists: rules/ddr5.yaml; init `DDR5_PACK`, `_ca_pack` (was `_lp_pack`), `_is_module`, `_clock_buses`; packs.py `shared_clock`, `_bits`; `Derive.bits`, `Group.trace_only` (also in lpddr5.yaml); tests/test_ddr5.py
- Next step will use: CHANGELOG since 0.28.0: D-304 to D-307; the interim report docs/reports/2026-12-28-phase-73-interim.md
- Run: uv run pytest -q tests/test_ddr5.py
- Decision: D-307
- Open/problem: 247 public files: init changes on one DDR5 board (two formats). No Versal board to try; DDR5 is not read by its balls; init's supply note names one net where a DDR5 board has VDD and VDDQ planes

### 03a-lpddr5-pack — done (0f6adee)
- What exists: rules/lpddr5.yaml; constraints/lpballs.py `Kind`, `LpDram`, `LPDDR5_BALLS`, `lpddr5s`, `lp_aliases`; init `_lp_pack`, `_lp_by_balls`, family `versal`; `Derive.only_with_reference`; tests/test_lpddr5.py
- Next step will use: `_command_bus` (CA0 to CA12 or, on an RDIMM half, CA0 to CA6 without WCK), ddr4.yaml's `topologies`, the UG863 DDR5 table in docs/triage/pack-sources.md
- Run: uv run pytest -q tests/test_lpddr5.py
- Decision: D-306
- Open/problem: 247 public files: init changes on the one LPDDR5 board alone. A package file headed `pin,min_ps,max_ps`, as init's notes write it, was refused; fixed. No Versal board to try; via stubs are not checked though UG863 asks for blind or back-drilled vias

### 02-lpddr5-sources — done (30244b5)
- What exists: docs/triage/pack-sources.md "LPDDR5 and DDR5"; step 03 split into 03a and 03b
- Next step will use: that table; constraints/lpballs.py `table`; the balls from the computer module and antmicro/lpddr5-testbed (74 of 74 signal balls agree)
- Run: no code changed
- Decision: D-305
- Open/problem: no open board with a Versal part; the sign of UG863's skew rows is concluded, not quoted: read again in 03a. Altera's tables could be read by eye later

### 01-memory-owner — done (7a4e726)
- What exists: constraints/init.py `_other_controller`, `_bus_maker`, `_bus_controller`; `Family.part` of PolarFire needs the T; tests/test_memory_owner.py; phase 73 opened with five step files
- Next step will use: docs/triage/pack-sources.md, a table like "Processors, second family"
- Run: uv run pytest -q tests/test_memory_owner.py
- Decision: D-304
- Open/problem: init of 247 public files: one changes, the board with the wrong limits. A controller with 200 pads or fewer is not told from a memory that no table of balls knows; the known part is then kept. Boards outside the repo that were looked at before the phase: 14 layers with 7,900 micro and buried vias read and measured (32 nets within 0.16 mm of a walk of our own), LPDDR5 without a pack
