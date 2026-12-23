# 01 — Missing package data in emitted rules, class priority in the reader

**Goal:** what `emit-kicad` writes and what the board reader assumes match KiCad.

**To do**
- `emit-kicad --board` when a `package_delays` file named in the constraints does not exist: today the rule is written
  as if the package had no delay (seen in 33/04 on a copy of artix-dc-scm: 2 rules instead of 0). Leave the group as a
  comment that names the missing file; the output line says it too. Same for `emit-altium` if it has the case.
- Board reader: a net matched by several class patterns takes the class with the lowest priority number, as KiCad 10
  does (D-165); equal priorities: first class by name. Check with kicad-cli; no net changes on the four public boards.

**Done when:** tests for both pass; no finding changes on the six boards; pushed.

**Out of scope:** new rule kinds.
