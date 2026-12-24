# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-49/04-phase49-gate](steps/phase-49/04-phase49-gate.md)
**Report counter:** 6/7 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-24-phase-49-interim.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48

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
| 49 | Blind runs | 7 | active |

## Phase 49 — Blind runs

| Step | State | Commit |
| --- | --- | --- |
| [01-first-round](steps/phase-49/01-first-round.md) | done | e3031e1 |
| [02a-pair-names](steps/phase-49/02a-pair-names.md) | done | b17f040 |
| [02b-bus-names](steps/phase-49/02b-bus-names.md) | done | 5648c96 |
| [02c-old-files](steps/phase-49/02c-old-files.md) | done | 5963d90 |
| [03-second-round](steps/phase-49/03-second-round.md) | done | db9f004 |
| [03b-memory-balls](steps/phase-49/03b-memory-balls.md) | done | e7ecfa4 |
| [04-phase49-gate](steps/phase-49/04-phase49-gate.md) | pending | |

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

### 03b-memory-balls — done (e7ecfa4)
- What exists: constraints/balls.py (`BALLS`, `drams`, `aliases`, `renamed`); constraints field `names`; init.py `build` compares `_build`'s groups with the balls; `CK`/`~{CK}` is a pair (pairs.py `_overbar`)
- Next step will use: docs/triage/blind-runs.md (both rounds, six rows), tests of 02a-03b for gate 49
- Run: uv run pytest -q tests/test_balls.py
- Decision: D-226
- Open/problem: only DDR3 x16 (96 balls); resistor arrays (RN) between memory and controller are not joined, such a bus gets no groups

### 03-second-round — done (db9f004)
- What exists: docs/triage/blind-runs.md, second round: nine boards, init counted against the DRAM's balls (strobes 10 of 14, before the fixes 10 of 14); docs/reports/2026-12-24-phase-49-interim.md
- Next step will use: constraints/lanes.py `strobe_of`, `_byte`; init.py `_pin_lanes`, `_group_lines`
- Run: the count is a scratch script; 03b brings the ball map into the package
- Decision: none
- Open/problem: on OrangeCrab the lanes of 02b are wrong (strobe names swapped against the balls); 03b must fix it

### 02c-old-files — done (5963d90)
- What exists: note of kicad.drc without a .kicad_pro; init notes on whose limits a memory pack holds and on a plane of the memory's supply (`_supply_plane`), both only without a known FPGA; the refusal of KiCad 5 files names `kicad-cli pcb upgrade`
- Next step will use: docs/triage/blind-runs.md (first-round table), scratch script `cp; kicad-cli pcb upgrade; init; check --tier 2`
- Run: uv run pytest -q tests/test_kicad_drc.py tests/test_bus_names.py
- Decision: none; the ground reference stays the guess (UG583 v1.29 p. 38, item 22: referenced to ground on the PCB)
- Open/problem: findings under default DRC rules are only explained, not left out
