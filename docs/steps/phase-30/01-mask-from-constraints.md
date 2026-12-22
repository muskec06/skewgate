# 01 — Mask data from the constraints file

**Goal:** a board whose file lacks the mask's eps_r (artix-dc-scm, butterstick, data-center-dram-tester) can
use the solved outer-layer speed without editing the board.

**To do**
- constraints.yaml key for the solder mask (thickness, eps_r, each optional, with a `source` like every
  limit); it fills or overrides the stackup's values. Units and validation as the other keys.
- SolvedDelays takes it; the t1.skew note says "from constraints" next to the values and names the source.
- `constraints init` writes the key commented out when the board gives no eps_r; docs/constraints.md.

**Done when:** tests pass; a board with the key gives the same result as one with the value in its
stackup; boards without the key unchanged; pushed.

**Out of scope:** default values (D-151); tolerances (02); entering values for the committed boards
without a citable source.
