# Phase 24 — ECP5 pins: archived handoff notes

### 01-ecp5-family-pack — done (b7196b3)
- What exists: rules/ecp5.yaml (io_standards ecp5: 28 IO_TYPEs, vcco_pin ^VCCIO(n), clock_pin PCLK[TC]n_n, io_bank never matches), tests/test_ecp5_family_pack.py; step 02 split into 02a (LPF) and 02b (pinout bank map)
- Next step will use: skewgate/board/xdc.py (port model), skewgate/constraints/schema.py FpgaSpec (xdc), skewgate/checks/t2/fpga_pins.py (ports, _banks), docs/constraints.md io_standards and fpga
- Run: uv run pytest -q tests/test_ecp5_family_pack.py
- Decision: D-124 (source FPGA-TN-02032 rev 1.4, Tables 3.1 and 5.1; PDF read locally, not committed)
- Open/problem: ECP5 pin functions carry no bank -> 02b; clock_pin is from pin names, not from TN-02032
