# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-55/04-phase55-gate](steps/phase-55/04-phase55-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-25-phase-54-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54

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
| 55 | Other FPGA makers | 4 | active |

## Phase 55 — Other FPGA makers

| Step | State | Commit |
| --- | --- | --- |
| [01-maker-sources](steps/phase-55/01-maker-sources.md) | done | 876c713 |
| [02-maker-packs](steps/phase-55/02-maker-packs.md) | done | 2b811df |
| [03-maker-boards](steps/phase-55/03-maker-boards.md) | done | ba19080 |
| [04-phase55-gate](steps/phase-55/04-phase55-gate.md) | pending | |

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

### 03-maker-boards — done (ba19080)
- What exists: docs/triage/blind-runs.md, sixth round; init.py `_strobed`, `_is_dram`, `_die_hint`; no DDR pack for SDR SDRAM, HyperRAM, PSRAM.
- Next step will use: gate parts packs (limits of the four packs), parts, no pack without strobes; findings of the own boards.
- Run: `uv run pytest -q tests/test_lpddr4_init.py tests/test_maker_packs.py`
- Decision: D-246 (a DDR pack needs a strobe name on the board).
- Open/problem: no public KiCad board with DDR3 beside an Altera or Gowin part was found; those packs are tested on built boards only.

### 02-maker-packs — done (2b811df)
- What exists: rules/altera-ddr3, altera-ddr3-balanced, efinix-lpddr4, gowin-ddr3.yaml; init.py `MAKER_PACKS` and four families; `within` in PackFile.
- Next step will use: `skewgate constraints init` on public boards with 5C, 5A, 10CX, GW2A, GW5A, Ti parts.
- Run: `uv run pytest -q tests/test_maker_packs.py`
- Decision: D-245 (recommendations are named as such; lengths only at the document's speed; `within`).
- Open/problem: Gowin's clock length and its +/-50 mil between groups are notes, not checks; DDR4 on Arria 10 still gets AMD's limits with a note.

### 01-maker-sources — done (876c713)
- What exists: docs/triage/pack-sources.md, section "Other FPGA makers": six rows with document, section and number.
- Next step will use: that section; rules/polarfire-ddr3.yaml and init.py `FAMILIES`, `POLARFIRE` as the model.
- Run: `grep -n "Other FPGA makers" -A 30 docs/triage/pack-sources.md`
- Decision: four packs of three makers: Altera DDR3 with and without write leveling, Efinix LPDDR4, Gowin DDR3.
- Open/problem: Lattice Nexus and Efinix Trion have no usable numbers; Altera and Efinix call theirs recommendations, the packs must say so.
