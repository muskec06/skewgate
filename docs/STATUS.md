# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-72/04-release-0280](steps/phase-72/04-release-0280.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-27-phase-71-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71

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
| 71 | First processor family: STM32MP | 6 | done (gate PASS) |
| 72 | Second processor family: TI AM6x | 5 | active |

## Phase 72 — Second processor family: TI AM6x

| Step | State | Commit |
| --- | --- | --- |
| [01-processor-sources](steps/phase-72/01-processor-sources.md) | done | dc2dcfa |
| [02-ti-packs](steps/phase-72/02-ti-packs.md) | done | 17a9de8 |
| [03-ti-boards](steps/phase-72/03-ti-boards.md) | done | 04bca73 |
| [04-release-0280](steps/phase-72/04-release-0280.md) | pending | |
| [05-phase72-gate](steps/phase-72/05-phase72-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 7.4 s, 6.9 s with a mask range in both values (gate 30 rerun in 35/03).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk judges no committed board (D-158, D-161): no cited DDR noise limit; with a rise time alone it lists the largest noise (D-197). Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- ST's package lengths for STM32MP are in zips whose terms could not be read (st.com did not answer on 2026-12-27); nothing downloaded.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-ti-boards — done (04bca73)
- What exists: `Group.microstrip_factor`, `max_pair_skew` as a length (constraints/schema.py, checks/t1/skew.py `_as_stripline`); board/adopt.py `with_nets`, `Board.adopted`; board/shorts.py `drilled`; rules/ti-am62x-ddr4.yaml in mil
- Next step will use: the counts in docs/triage/pack-sources.md "Seen on the three boards"; changes since 0.27.0 are D-300 to D-303
- Run: uv run pytest -q tests/test_ti_packs.py tests/test_adopt.py
- Decision: D-302 (replaces part of D-301), D-303
- Open/problem: 247 public files give the same tier-1 findings as before. An Altium import leaves areas without a fill where another area lies over them: t1.open_net reports them, true for the file. No public AM62x/AM62A LPDDR4 board

### 02-ti-packs — done (17a9de8)
- What exists: rules/ti-{am62x-ddr4,am62x-lpddr4,am62a-lpddr4,am64x-lpddr4,j722s-lpddr4}.yaml, constraints/init.py `TI_PACKS` and 4 families, `Group.min_skew` (schema, t1.skew, exports), `_undecided` for ps, package delay file by pin function
- Next step will use: `skewgate constraints init` on the 3 boards; `fpga:` entry with `package_delays` (pin,min_ps,max_ps)
- Run: uv run pytest -q tests/test_ti_packs.py
- Decision: D-301
- Open/problem: 247 public files give the same tier-1 findings as before (21 fail to load, as before); boards from Allegro have no stackup, so t1.skew skips there until one is entered; BeaglePlay from Altium has 16 skew findings against 2 and 4 ps, not looked at yet

### 01-processor-sources — done (dc2dcfa)
- What exists: docs/triage/pack-sources.md "Processors, second family (phase-72/01)" with TI's numbers and pages; step files of phase 72
- Next step will use: rules/stm32mp1-ddr3.yaml (`clock` and lag window), constraints/init.py `FAMILIES`, `Family.processor`, `ST_PACKS`; `Group.with_package` (lengths only today, checks/t1/skew.py `_undecided`)
- Run: grep -n "Processors, second family" -A 45 docs/triage/pack-sources.md
- Decision: D-300 (TI AM6x)
- Open/problem: boards by `kicad-cli pcb import` from openbeagle.org (beagleplay, pocketbeagle-2, beagley-ai; LFS files); from Allegro no stackup and many shorts
