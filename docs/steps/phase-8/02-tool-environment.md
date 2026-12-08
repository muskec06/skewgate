# 02 — Tool environment

**Goal:** A reproducible environment with kicad-cli (KiCad 9/10) and openEMS for the `kicad` and `slow` tests.

**To do**
- Owner decision: where (own machine, CI runner, cloud environment with a setup script) — STOP and ask.
- Then: setup script or docs/tooling.md with exact install commands; `bash scripts/setup.sh` reports both tools.

**Done when:** both tools found by `scripts/setup.sh` in the chosen environment; pushed.

**Out of scope:** linking either tool (subprocess only).
