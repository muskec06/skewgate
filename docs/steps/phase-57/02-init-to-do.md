# 02 — init says what to fill in, in order

**Goal:** after `constraints init` the reader knows the few values that make more checks run, and which checks.

**To do**
- init prints up to a dozen "check:" lines of equal weight. Group them: first "to fill in" (field, what for, where it is found), then what init
  assumed and wants checked, then remarks. One line per missing value, whatever the number of groups.
- The YAML comments stay as they are; the tests that read notes move to the new grouping without losing one.

**Done when:** tests; the output on the blind boards read before and after, line counts in docs/triage/blind-runs.md; quick start updated; pushed.

**Out of scope:** new guesses.
