# 02 — Reference plane over the real copper

**Goal:** t2.reference_plane finds gaps in the filled plane: slots, islands and zones of other nets inside the outline.

**Read:** skewgate/checks/t2/reference.py; the board model of step 01

**To do**
- Test the track points against the fills. The void around the net's own via or pad is not a gap of the route; it is left
  out by its geometry, not by a guessed length. Trial of phase-42/04: such voids are up to 0.5 mm long.
- A finding names the longest single gap and its place, the total and the number of gaps.
- Trial on the seven boards; decide what a gap over a foreign via's antipad is (error, warning or note) with the reason in
  DECISIONS. Trial of phase-42/04 on zynq7035-som: 0 mm by outlines; by fills 34 gaps over 1 mm, the longest 2.07 mm (PL_DDR_RAS_B_S0, In5.Cu).
- Update docs/triage for the boards whose findings change, each new row with its evidence from the board file.

**Done when:** triage OK on all seven boards; seeded plane gaps are still found; pushed.

**Out of scope:** impedance over a gap; return current solves.
