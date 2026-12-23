# 02 — Triage of the first run

**Goal:** every own finding on the new board has a verdict, and what the tool got wrong is fixed at the cause.

**To do**
- docs/triage/zynq7020-som.yaml: verdict per own finding; proof is a second measurement (KiCad's DRC values, the
  coordinates in the file), not the tool's own number (lesson of 33/03b).
- False alarms and wrong guesses of `init`: fix the cause with a test on a small fixture; no board name in code.
  If there are more than three causes, split into 02a/02b.
- The other six boards keep their findings, or each change is explained.

**Done when:** no open row; tests pass; pushed.

**Out of scope:** new rule kinds.
