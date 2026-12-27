# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-71/05-release-0270](steps/phase-71/05-release-0270.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-27-phase-71-interim.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate PASS with the owner's pkg_delays.csv, D-096) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | done (gate PASS) |
| 14 | Coverage II | 4 | done (gate PASS) |
| 15 | Workflow | 4 | done (gate PASS) |
| 16 | Review speed | 4 | done (gate PASS) |
| 17 | Review in CI | 4 | done (gate PASS) |
| 18 | Speed II | 4 | done (gate PASS) |
| 19 | Repeatability | 4 | done (gate PASS) |
| 20 | Transparency | 4 | done (gate PASS) |
| 21 | Onboarding | 4 | done (gate PASS) |
| 22 | Onboarding II | 4 | done (gate PASS) |
| 23 | Second FPGA vendor | 4 | done (gate PASS) |
| 24 | ECP5 pins | 5 | done (gate PASS) |
| 25 | Two ranks | 4 | done (gate PASS) |
| 26 | Fly-by | 4 | done (gate PASS) |
| 27 | Fly-by II | 7 | done (gate PASS) |
| 28 | DIMM and naming | 4 | done (gate PASS) |
| 29 | Outer-layer delay | 4 | done (gate PASS) |
| 30 | Stackup tolerance | 4 | done (gate PASS) |
| 31 | Release 0.4.0 | 4 | done (gate PASS) |
| 32 | Crosstalk along the route | 4 | done (gate PASS) |
| 33 | Rules in KiCad | 5 | done (gate PASS) |
| 34 | Release 0.5.0 | 4 | done (gate PASS) |
| 35 | Field validation II | 4 | done (gate PASS) |
| 36 | One signal, Zynq pins | 4 | done (gate PASS) |
| 37 | Release 0.6.0 | 4 | done (gate PASS) |
| 38 | Solve instead of screen | 4 | done (gate PASS) |
| 39 | Every section solved | 4 | done (gate PASS) |
| 40 | Solved on every change | 4 | done (gate PASS) |
| 41 | Tolerance and ranking | 4 | done (gate PASS) |
| 42 | What would meet the limit | 4 | done (gate PASS) |
| 43 | Planes as filled | 4 | done (gate PASS) |
| 44 | Release 0.9.0 | 4 | done (gate PASS) |
| 45 | Sound input | 4 | done (gate PASS) |
| 46 | Planes to act on | 4 | done (gate PASS) |
| 47 | UltraScale+ | 7 | done (gate PASS) |
| 48 | Release 0.10.0 | 4 | done (gate PASS) |
| 49 | Blind runs | 9 | done (gate PASS) |
| 50 | Third round, release 0.11.0 | 5 | done (gate PASS) |
| 51 | DDR4 and x8 by the balls | 4 | done (gate PASS) |
| 52 | LPDDR4 | 4 | done (gate PASS) |
| 53 | PolarFire and an LPDDR4 board | 4 | done (gate PASS) |
| 54 | PolarFire DDR and 0.12.0 | 4 | done (gate PASS) |
| 55 | Other FPGA makers | 4 | done (gate PASS) |
| 56 | What the report says first | 4 | done (gate PASS) |
| 57 | Measured without a limit | 5 | done (gate PASS) |
| 58 | What the reader leaves out | 5 | done (gate PASS) |
| 59 | Files from other tools | 6 | done (gate PASS) |
| 60 | Everyday use with other tools | 4 | done (gate PASS) |
| 61 | Places, sizes, release | 4 | done (gate PASS) |
| 62 | Honest connections | 4 | done (gate PASS) |
| 63 | Copper that leads nowhere | 4 | done (gate PASS) |
| 64 | How close to the limit | 4 | done (gate PASS) |
| 65 | Files without a DRC | 4 | done (gate PASS) |
| 66 | Copper where the file has it | 4 | done (gate PASS) |
| 67 | Nothing left unread | 5 | done (gate PASS) |
| 68 | Faster on large boards | 5 | done (gate PASS) |
| 69 | Pads that meet, files read faster | 4 | done (gate PASS) |
| 70 | Corners of IPC-2581 pads | 3 | done (gate PASS) |
| 71 | First processor family: STM32MP | 6 | active |

## Phase 71 — First processor family: STM32MP

| Step | State | Commit |
| --- | --- | --- |
| [01-processor-sources](steps/phase-71/01-processor-sources.md) | done | 1a315fe |
| [02-limits-in-length](steps/phase-71/02-limits-in-length.md) | done | 3eb4c8b |
| [03-stm32mp-packs](steps/phase-71/03-stm32mp-packs.md) | done | 2cb86ce |
| [04-stm32mp-boards](steps/phase-71/04-stm32mp-boards.md) | done | ef9f122 |
| [05-release-0270](steps/phase-71/05-release-0270.md) | pending | |
| [06-phase71-gate](steps/phase-71/06-phase71-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 7.4 s, 6.9 s with a mask range in both values (gate 30 rerun in 35/03).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk judges no committed board (D-158, D-161): no cited DDR noise limit; with a rise time alone it lists the largest noise (D-197). Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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
