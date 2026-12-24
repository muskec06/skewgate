# 03c — Commands behind series parts

**Goal:** the balls are read on boards with series resistors or net ties in the command nets too.

Found while writing gate 49: with names that say nothing, init found every group of artix-dc-scm and butterstick again, and none of
the two Zynq boards, whose command nets pass series resistors.

**To do**
- All nets of a chain of series parts are one signal: they share its name in `names`, and devices on different taps are on one
  bus. Boards with several buses get one prefix each.

**Done when:** init finds the groups of all four boards again with such names; init output of the boards here unchanged; pushed.

**Out of scope:** resistor arrays with several signals in one part.
