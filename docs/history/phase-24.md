# Phase 24 history

## Phase 24 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-ecp5-family-pack](../steps/phase-24/01-ecp5-family-pack.md) | done | 28 IO_TYPEs; bank map moved to 02b |
| [02a-lpf-reader](../steps/phase-24/02a-lpf-reader.md) | done | LPF fixture gives the XDC fixture's 4 findings |
| [02b-ecp5-pinout-banks](../steps/phase-24/02b-ecp5-pinout-banks.md) | done | banks from pinout CSV by column name |
| [03-butterstick-pins](../steps/phase-24/03-butterstick-pins.md) | done | fpga U4 ecp5; 0 new T2 rows (no LPF upstream) |
| [04-phase24-gate](../steps/phase-24/04-phase24-gate.md) | done | gate PASS |

## Handoff notes

### 01-ecp5-family-pack — done (b7196b3)
- What exists: rules/ecp5.yaml (io_standards ecp5: 28 IO_TYPEs, vcco_pin ^VCCIO(n), clock_pin PCLK[TC]n_n, io_bank never matches), tests/test_ecp5_family_pack.py; step 02 split into 02a (LPF) and 02b (pinout bank map)
- Next step will use: skewgate/board/xdc.py (port model), skewgate/constraints/schema.py FpgaSpec (xdc), skewgate/checks/t2/fpga_pins.py (ports, _banks), docs/constraints.md io_standards and fpga
- Run: uv run pytest -q tests/test_ecp5_family_pack.py
- Decision: D-124 (source FPGA-TN-02032 rev 1.4, Tables 3.1 and 5.1; PDF read locally, not committed)
- Open/problem: ECP5 pin functions carry no bank -> 02b; clock_pin is from pin names, not from TN-02032

### 02a-lpf-reader — done (6384a37)
- What exists: skewgate/board/lpf.py (parse_lpf/load_lpf -> LpfResult(ports, unknown)), FpgaSpec.lpf (not with xdc), t2.fpga_pins reads XDC or LPF (_Ctx.kind), tests/fixtures/constraints/fpga.lpf, tests/test_lpf.py
- Next step will use: skewgate/checks/t2/fpga_pins.py (_banks, io_bank use in _check_fpga), FpgaSpec (new pinout field), skewgate/board/ (new pinout reader), skewgate/report/explain.py t2.fpga_pins fields
- Run: uv run pytest -q tests/test_lpf.py tests/test_fpga_pins.py
- Decision: D-125
- Open/problem: on ECP5 only pin/net and clock checks run until 02b gives banks

### 02b-ecp5-pinout-banks — done (e6c7f5b)
- What exists: skewgate/board/pinout.py (parse_pinout/load_pinout -> Pinout.banks(pkg), best_package(balls)), FpgaSpec.pinout/pinout_package, IoStandards.io_pin (ecp5 ^P[LRTB]n[A-D]), fpga_pins _pin_banks (cover >= 0.9, note names column), tests/test_pinout.py + fixtures/constraints/ecp5_pinout.csv (synthetic)
- Next step will use: boards/butterstick/constraints.yaml (fpga entry), skewgate/constraints/init.py FAMILIES (fpga entry for ECP5), FpgaSpec(lpf, pinout)
- Run: uv run pytest -q tests/test_pinout.py tests/test_lpf.py
- Decision: D-126
- Open/problem: real Lattice pinout CSV layout not verified here (columns found by name); butterstick has no LPF in repo yet

### 03-butterstick-pins — done (7a0d197)
- What exists: init Family.pin_files + ecp5 pack (writes `fpga:` on ECP5), boards/butterstick/constraints.yaml (includes ecp5, fpga U4 family ecp5, no lpf), tests in test_butterstick_pack.py / test_constraints_init.py, report docs/reports/2026-12-20-phase-24-interim.md
- Next step will use: scripts/gate_phase23.py (pattern), scripts/run_gates.py, tests/test_lpf.py, tests/test_pinout.py, docs/PROJECT.md section 6
- Run: uv run pytest -q tests/test_butterstick_pack.py tests/test_constraints_init.py
- Decision: D-127; T2 findings 362 unchanged, t2.fpga_pins rows: 0 (skipped: no LPF upstream)
- Open/problem: gate 23 init check now accepts extra includes; gates 5, 8-23 stale until the gate reruns

### 04-phase24-gate — done (e310d78)
- What exists: scripts/gate_phase24.py -> evals/phase24_gate.json (ecp5 28 cited IO_TYPEs, LPF fixture 0 unknown lines, pinout picks CABGA381, init family ecp5, butterstick t2.fpga_pins skipped with the named reason, gates 5/8-23 fresh), report docs/reports/2026-12-20-phase-24-phase-end.md, docs/steps/phase-25/
- Next step will use: boards/butterstick/constraints.yaml (endpoints per group), rules/ecp5-ddr3.yaml addr_cmd/ck_pairs, docs/triage/butterstick.md + butterstick.yaml, tests/test_butterstick_pack.py
- Run: uv run python scripts/run_gates.py 24
- Decision: D-128 (phase 25 = two ranks); gates 22/23 accept extra includes after the pack name
- Open/problem: none
