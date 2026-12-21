# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-28/02-dimm-windows](steps/phase-28/02-dimm-windows.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-21-phase-27-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27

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
| 28 | DIMM and naming | 4 | active |

## Phase 28 — DIMM and naming

| Step | State | Commit |
| --- | --- | --- |
| [01-tc-pair-names](steps/phase-28/01-tc-pair-names.md) | done | `_T`/`_C` judged as `_P`/`_N`; board findings unchanged |
| [02-dimm-windows](steps/phase-28/02-dimm-windows.md) | pending | |
| [03-zynq-verdicts](steps/phase-28/03-zynq-verdicts.md) | pending | |
| [04-phase28-gate](steps/phase-28/04-phase28-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 01-tc-pair-names — done (27daacd)
- What exists: skewgate/constraints/pairs.py (PAIR_SUFFIXES, pair_names, find_pair, is_net_or_pair, complement, same_pair), used by packs, init, t1.skew, spacing, crosstalk, sim/select, eval/seed
- Next step will use: rules/ddr4.yaml and ddr3.yaml dqs_pair templates, packs.resolve/derive_groups, ConstraintSet (schema.py) for the topology choice, docs/triage/data-center-dram-tester.yaml (16 clock_lag rows)
- Run: uv run pytest -q tests/test_skew.py
- Decision: D-145
- Open/problem: ddr3-family pack regexes match only `_P`/`_N`; no committed board uses `_T`/`_C`, proven on a builder board

### 04-phase27-gate — done (7da69a5)
- What exists: scripts/gate_phase27.py (public_board, ddr4, per_device, gates) -> evals/phase27_gate.json PASS; phase-28 step files; report docs/reports/2026-12-21-phase-27-phase-end.md
- Next step will use: packs.resolve pick(), skew _refs/_named_delay/_pair_findings (only `_P`/`_N` today), tests/fixtures/builder.py
- Run: cd scripts && uv run python3 gate_phase27.py
- Decision: D-144 (phase 28 = DIMM and naming)
- Open/problem: run gates with `uv run` (compare_triage imports skewgate); gate 16 passed at 9.4 s only on an idle CPU (kicad-cli DRC alone 9.1 s here); kicad-cli 9 cannot load zynq7035-som (KiCad 10)

### 03-per-device-summary — done (b5c1e7e)
- What exists: report/model.py DeviceRow + Report.devices, skew.device_rows()/_GroupResult/lag_window(), CheckResult.devices, write.device_lines()/device_parts(), HTML "Per device" table
- Next step will use: scripts/gate_phase26.py as the template for gate_phase27.py; run_gates.py 5 8..27; tests test_flyby_fixture::test_device_rows, test_butterstick_pack::test_device_rows
- Run: uv run pytest -q tests/test_flyby_fixture.py tests/test_butterstick_pack.py -k device_rows
- Decision: D-143 (address/command = group name holds ADDR)
- Open/problem: butterstick summary now reaches the 30-line cap (last not-checked lines go to findings.json)
