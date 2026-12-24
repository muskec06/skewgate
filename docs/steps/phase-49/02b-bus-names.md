# 02b — Bus names

**Goal:** init finds a memory bus whose names have no `_` before the signal, or data nets called D<n>
(docs/triage/blind-runs.md, problem 2).

**To do**
- Any prefix with enough DQ<n> nets counts, the other signals of that bus are read after the same prefix.
- `D<n>` counts only on a net of a memory device with strobes under the same prefix. Mask names DQM<n>, LDM/UDM.

**Done when:** tests with such names on a fixture of our own; init output of the boards here unchanged; pushed.

**Out of scope:** LPDDR4.
