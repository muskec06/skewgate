# 02 — Planes from the fills in `constraints init`

**Goal:** `constraints init` proposes plane layers and reference nets from the copper that is there.

**Read:** skewgate/constraints/init.py `PLANE_COVER`, `NET_COVER`, the zone cover part; docs/constraints.md

**To do**
- Cover per layer and net from the fills where the file has them, else outlines as now.
- Compare the proposals on the seven boards before and after; explain each difference.
- When tracks of a group lie over a supply plane where the ground is missing, say so in the proposal as a comment, with the
  length: whether the supply may count as reference is the owner's decision.

**Done when:** proposals compared in the handoff note; tests for both ways; pushed.

**Out of scope:** changing the constraints of the committed boards.
