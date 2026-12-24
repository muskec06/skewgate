# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-47/03b-lanes-by-pin](steps/phase-47/03b-lanes-by-pin.md)
**Report counter:** 4/7 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-24-phase-46-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46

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
| 47 | UltraScale+ | 4 | active |

## Phase 47 — UltraScale+

| Step | State | Commit |
| --- | --- | --- |
| [01-ultrascale-pack](steps/phase-47/01-ultrascale-pack.md) | done | e70c09d |
| [02-ultrascale-init](steps/phase-47/02-ultrascale-init.md) | done | f3c740f |
| [02b-two-buses-one-pack](steps/phase-47/02b-two-buses-one-pack.md) | done | 590cd0e |
| [03a-pair-signs](steps/phase-47/03a-pair-signs.md) | done | 0f7d577 |
| [03b-lanes-by-pin](steps/phase-47/03b-lanes-by-pin.md) | pending | |
| [03-ultrascale-board](steps/phase-47/03-ultrascale-board.md) | pending | |
| [04-phase47-gate](steps/phase-47/04-phase47-gate.md) | pending | |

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

### 03a-pair-signs — done (0f7d577)
- What exists: pairs.py `+`/`-`, `true_suffix`, `pair_base`; `#` in the packs' name patterns; fpga_pins `norm` (CK+ is ck_p, CS# is cs_n); init `PLANE_TRACKS`; tests/test_pair_signs.py
- Next step will use: `derive_groups`, init `_flyby`; `Pad.pin_function` of FPGA and memory
- Run: uv run pytest -q tests/test_pair_signs.py
- Decision: D-216
- Open/problem: the board that showed it (bbenchoff/UltrascaleSBC, XCZU3EG, two x16 DDR4) has no license and stays outside the repository

### 02b-two-buses-one-pack — done (590cd0e)
- What exists: packs.py `bus_labels(buses, nets)`, `derive_groups(..., bus)`; schema `prefixes_of(pack)`; init.py `_has_addresses`, `_dimm_packs`; tests/test_two_buses.py
- Next step will use: `skewgate constraints init` on an UltraScale+ board; boards/README.md for the license record
- Run: uv run pytest -q tests/test_two_buses.py
- Decision: D-215 (names end in the prefix where two buses would share them; before, the later pack's group silently replaced the earlier)
- Open/problem: impedance targets are per pack, not per bus: with ddr4 and ultrascale-ddr3 on one board every net is judged by all targets that match

### 02-ultrascale-init — done (f3c740f)
- What exists: `FAMILIES["ultrascale"]`, `Family.ps_pack`; rules/ultrascale-ddr3.yaml; note in rules/ddr4.yaml; tests/test_ultrascale_init.py
- Next step will use: packs.py `derive_groups(pack, derive, nets, only_prefix)`, `resolve`; init.py `buses`, `_bus_pack`, `_tied_buses`
- Run: uv run pytest -q tests/test_ultrascale_init.py
- Decision: D-214: UG583 has one set of limits for PL and PS, so no PS pack; DDR3 there differs from the 7-series pack, so a pack of its own
- Open/problem: a second bus with the same pack is not written by init (new step 02b); Kintex-7, Virtex-7 and Spartan-7 parts are still unknown to init
