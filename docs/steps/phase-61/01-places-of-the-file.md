# 01 — Places in the coordinates of the file

**Goal:** a person at Altium or Allegro types the place of a finding into their tool and lands on it.

**To do**
- The board model has y pointing down in mm (D-047); an IPC-2581 file has y pointing up, often in inch. Findings at (50.12, -31.21) are at
  (50.12, 31.21) mm there. Show x and y as the file has them, with its unit, in the text, the page and its map, and `diff`.
- findings.json keeps x and y; an optional field says how to turn them into those of the file.

**Done when:** tests on all report kinds; the place of a pad in a report equals the one in the file, in mm and inch; KiCad boards give the
same reports as before; pushed.

**Out of scope:** the origin a person sets inside the other tool; KiCad's drill origin.
