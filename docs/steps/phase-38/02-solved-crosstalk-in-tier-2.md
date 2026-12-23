# 02 — Solved crosstalk in tier 2

**Goal:** t2.crosstalk reports the solved noise, not the screen's bound. The screen flags 96 of 172 trial nets that
solve under 5 % (D-161); each is a false alarm a person has to look at.

**To do**
- Nets whose screen value is over the limit are solved with the tier-3 sum (`solve_part`) inside t2.crosstalk; a net
  under the limit in the screen needs no solve, as the screen is a bound.
- The finding names the method (solved, or bound where a cross-section has no solve) and keeps rule id and fields.
- Measure tier 2 on all trial boards of docs/triage/pack-sources.md; budget 5 minutes, aim under 30 s.
- Decide what tier 3 still does for crosstalk, so one net does not give two findings.

**Done when:** no trial net is flagged that solves under its limit; times recorded; decision written; pushed.

**Out of scope:** switching the check on in the packs: a DDR noise limit is still not cited (D-158).
