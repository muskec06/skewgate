# Phase 9 history

### 01-crosstalk-screen-calibration — done (670b26f)
- What exists: scripts/calibrate_crosstalk.py → evals/crosstalk_calibration.json (200 sections, max c 0.340), crosstalk.py KB_MAX 0.40 / Coupling.calibrated, numpy red-black SOR in sim/coupled.py (20x faster)
- Next step will use: skewgate/constraints/schema.py ImpedanceTarget, rules/ddr4.yaml impedance, sim/select.py `_target`
- Run: uv run pytest -q tests/test_crosstalk.py tests/test_coupled.py
- Decision: D-064
- Open/problem: screen still 2.7-3.5x above the solve on DDR4 DQ (one constant for all w/h, t/h); no board enables t2.crosstalk yet
