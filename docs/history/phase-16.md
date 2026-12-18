# Phase 16 — older handoff notes

### phase-4/02b-package-delays (owner file) — done (1769861)
- What exists: boards/artix-dc-scm/constraints.yaml fpga block (pkg_delays.csv, not in git), skew.py missing_package_files (absent file -> note, no failure), gate_phase4.py requires the file, triage 33 undecided -> 36 true
- Next step will use: skewgate/checks/registry.py (run_checks) for phase-16/01
- Run: uv run python scripts/gate_phase4.py
- Decision: D-096 (replaces D-095)
- Open/problem: package delay does not offset board lengths: DQ skew 6.7-45 ps vs 5 ps, ADDR 27-84 ps vs 25 ps; DRAM-side package delay still unknown
