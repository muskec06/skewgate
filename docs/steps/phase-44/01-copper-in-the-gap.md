# 01 — Name the copper in the gap

**Goal:** a t2.reference_plane finding says what lies there instead of the reference: nothing, or the plane of another net.

**Read:** skewgate/checks/t2/reference.py; skewgate/board/planes.py `Planes`

**To do**
- At the longest gap name the copper above and below ("In3.Cu: +1V5_DDR_1; In1.Cu: none"). A track over a supply plane and a
  track over a slot need different fixes, and a guideline may allow the supply as reference (owner's choice in `reference`).
- Same words in all reports; the cause line counts both kinds.
- The triage reasons of phase 43 already hold this by hand: compare all 254 of them with the new text.

**Done when:** the text agrees with the triage reasons on all boards; triage OK; pushed.

**Out of scope:** new limits; judging whether a supply plane is good enough.
