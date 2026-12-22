# 01 — Crosstalk screen along the route

**Goal:** t2.crosstalk adds up coupled noise piece by piece, each at its own gap.
Today the smallest gap of a pair counts for the whole coupled length (D-158), so on the public
boards nearly every data net is over a 5 % trial limit.

**To do**
- In checks/t2/crosstalk.py keep the parallel pieces of a pair (length, gap, layer, position along the
  victim); noise = the largest sum of piece bounds inside one saturation length, each piece weighted with
  its share of it. Still an upper bound: say in the docstring why, with the source for the near-end model.
- The sum over aggressors (D-085) takes the same window where the position is known.
- Hand-calculated tests: one constant gap (value as today), a short neck (value falls), two necks further
  apart than one saturation length (not added).

**Done when:** tests pass; the constant-gap value is unchanged; T2 time on the reference board recorded; pushed.

**Out of scope:** changes to the KB table; a default limit (D-007); the tier-3 solve (02).
