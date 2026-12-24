# 01 — The width that meets the target

**Goal:** an impedance finding gives the trace width (for a pair: the width at the drawn gap) that would meet the target in
this stackup, so the reader need not open another calculator. It is a number for a person; skewgate edits nothing.

**To do**
- Inverse solve per finding: width with |Z - target| under 0.1 ohm, by a bracketed search on the own 2D solve (Z falls with
  width); limits of the search and what is said when no width in it fits (e.g. the dielectric is too thin).
- Message: `target met at w 0.137 mm`; the mask and copper thickness are those of the finding.
- The same width for all findings of one layer and target is solved once. T2 time before and after.
- Check: the solved width put back into the forward solve gives the target; compare with a closed form for thin copper.
- docs/t3.md, docs/rules.md, CHANGELOG, goldens.

**Done when:** every impedance finding of the committed boards names a width or says why not; tests; pushed.

**Out of scope:** changing boards; choosing a gap; manufacturability limits.
