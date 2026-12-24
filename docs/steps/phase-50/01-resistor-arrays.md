# 01 — Resistor arrays

**Goal:** nets on both sides of a resistor array between memory and controller are one signal.

sbc_allwinner_a13 (docs/triage/blind-runs.md) gets no groups: each data net ends at an RN<n> with four resistors.

**To do**
- Read a part as a series array only on evidence: reference RN/RA/RP or R, resistor value, an even number of pads, and a pin pairing
  that follows from pin names or from the pad positions. Where the pairing is not certain, no joining and a note.
- The joined nets go the way of single series resistors (board/graph.py, tie chains): length, skew, `names`.

**Done when:** init finds the groups of that board (counted against the balls); init output and own findings of the boards here
unchanged, or each change explained; T1 time within its budget; pushed.

**Out of scope:** termination arrays with a common pin; filters and level shifters.
