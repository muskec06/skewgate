# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-73/05-phase73-gate](steps/phase-73/05-phase73-gate.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-28-phase-73-interim.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72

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
| 72 | Second processor family: TI AM6x | 5 | done (gate PASS) |
| 73 | The right limits | 6 | active |

## Phase 73 — The right limits

| Step | State | Commit |
| --- | --- | --- |
| [01-memory-owner](steps/phase-73/01-memory-owner.md) | done | 7a4e726 |
| [02-lpddr5-sources](steps/phase-73/02-lpddr5-sources.md) | done | 30244b5 |
| [03a-lpddr5-pack](steps/phase-73/03a-lpddr5-pack.md) | done | 0f6adee |
| [03b-ddr5-pack](steps/phase-73/03b-ddr5-pack.md) | done | 74e72ae |
| [04-release-0290](steps/phase-73/04-release-0290.md) | done | 8b184e7 |
| [05-phase73-gate](steps/phase-73/05-phase73-gate.md) | pending | |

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
