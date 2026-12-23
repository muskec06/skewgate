# 03 — Pair skew and strobe skew as KiCad rules

**Goal:** the pack limits that are only comments today become rules where KiCad can hold them.
On the four public boards KiCad gets 0 or 1 rule from the packs.

**To do**
- Pair skew: `(constraint skew (within_diff_pairs) (max ..))` (accepted by kicad-cli 10.0.9 in 32/03).
- Skew against a strobe or clock: KiCad compares each net with the longest one of the matched set. Measure on the
  fixtures what a rule over group + reference net flags against t1.skew. Write it only if it never misses a
  t1.skew finding, with a comment that says how it differs; else keep the comment and record why.
- Goldens, docs/workflows.md, docs/rules.md.

**Done when:** rules fire on the skewed fixtures and stay silent on the matched ones with kicad-cli 10; pushed.

**Out of scope:** impedance, spacing by a factor of the width.
