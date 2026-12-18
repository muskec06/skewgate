# 01 — Version 0.2.0 and a review guide

**Goal:** The phase 14-16 additions are released as 0.2.0 and a board reviewer has one page that explains them.

**To do**
- pyproject version 0.2.0; CHANGELOG.md "0.2.0" entry from "Unreleased" (inner-layer impedance, summed crosstalk, `--baseline`, return vias, `triage init/update`, parallel T3, concurrent DRC, `diff`, HTML verdicts).
- docs/review.md: the review loop (run, triage init, verdicts, `--baseline`, `diff`, `--html --baseline --previous`) on the HDI fixture with real commands and output excerpts; link from README.
- Goldens with the version string; tests/test_package.py stays green (wheel install).

**Done when:** tests pass (incl. `package` marker); pushed. No package-index upload (D-093).

**Out of scope:** new checks.
