# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-24/04-phase24-gate](steps/phase-24/04-phase24-gate.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-20-phase-24-interim.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23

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
| 24 | ECP5 pins | 4 | active |

## Phase 24 — ECP5 pins

| Step | State | Commit |
| --- | --- | --- |
| [01-ecp5-family-pack](steps/phase-24/01-ecp5-family-pack.md) | done | 28 IO_TYPEs; bank map moved to 02b |
| [02a-lpf-reader](steps/phase-24/02a-lpf-reader.md) | done | LPF fixture gives the XDC fixture's 4 findings |
| [02b-ecp5-pinout-banks](steps/phase-24/02b-ecp5-pinout-banks.md) | done | banks from pinout CSV by column name |
| [03-butterstick-pins](steps/phase-24/03-butterstick-pins.md) | done | fpga U4 ecp5; 0 new T2 rows (no LPF upstream) |
| [04-phase24-gate](steps/phase-24/04-phase24-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-butterstick-pins — done (7a0d197)
- What exists: init Family.pin_files + ecp5 pack (writes `fpga:` on ECP5), boards/butterstick/constraints.yaml (includes ecp5, fpga U4 family ecp5, no lpf), tests in test_butterstick_pack.py / test_constraints_init.py, report docs/reports/2026-12-20-phase-24-interim.md
- Next step will use: scripts/gate_phase23.py (pattern), scripts/run_gates.py, tests/test_lpf.py, tests/test_pinout.py, docs/PROJECT.md section 6
- Run: uv run pytest -q tests/test_butterstick_pack.py tests/test_constraints_init.py
- Decision: D-127; T2 findings 362 unchanged, t2.fpga_pins rows: 0 (skipped: no LPF upstream)
- Open/problem: gate 23 init check now accepts extra includes; gates 5, 8-23 stale until the gate reruns

### 02b-ecp5-pinout-banks — done (e6c7f5b)
- What exists: skewgate/board/pinout.py (parse_pinout/load_pinout -> Pinout.banks(pkg), best_package(balls)), FpgaSpec.pinout/pinout_package, IoStandards.io_pin (ecp5 ^P[LRTB]n[A-D]), fpga_pins _pin_banks (cover >= 0.9, note names column), tests/test_pinout.py + fixtures/constraints/ecp5_pinout.csv (synthetic)
- Next step will use: boards/butterstick/constraints.yaml (fpga entry), skewgate/constraints/init.py FAMILIES (fpga entry for ECP5), FpgaSpec(lpf, pinout)
- Run: uv run pytest -q tests/test_pinout.py tests/test_lpf.py
- Decision: D-126
- Open/problem: real Lattice pinout CSV layout not verified here (columns found by name); butterstick has no LPF in repo yet

### 02a-lpf-reader — done (6384a37)
- What exists: skewgate/board/lpf.py (parse_lpf/load_lpf -> LpfResult(ports, unknown)), FpgaSpec.lpf (not with xdc), t2.fpga_pins reads XDC or LPF (_Ctx.kind), tests/fixtures/constraints/fpga.lpf, tests/test_lpf.py
- Next step will use: skewgate/checks/t2/fpga_pins.py (_banks, io_bank use in _check_fpga), FpgaSpec (new pinout field), skewgate/board/ (new pinout reader), skewgate/report/explain.py t2.fpga_pins fields
- Run: uv run pytest -q tests/test_lpf.py tests/test_fpga_pins.py
- Decision: D-125
- Open/problem: on ECP5 only pin/net and clock checks run until 02b gives banks
