# 03 — TI boards

**Goal:** the packs give findings that hold when looked at on the public boards.

**To do**
- BeaglePlay (from Altium and from Allegro), PocketBeagle 2, BeagleY-AI, from `init` to the report. Look at every finding: true, false or not to be decided.
- Files that `kicad-cli pcb import` makes from Allegro: no stackup, and 34 to 1,524 shorts in t1.short on boards that were built. Find out
  whether the importer or skewgate is wrong; the two files of BeaglePlay can be held against each other.
- Package delays of the guide as a file outside the repo: how many verdicts change?
- Boards and findings stay outside the repo; the repo gets counts and faults of skewgate only. Tests on fixtures of our own.

**Done when:** no false finding left without a known cause; pushed.

**Out of scope:** judging the designs in the repo.
