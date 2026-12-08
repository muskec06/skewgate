# skewgate

Tiered check pipeline for FPGA + DDR boards designed in KiCad 10.

skewgate compiles vendor guidelines into constraints, checks the board in
three speed tiers and prints one short report:

| Tier | Budget | Checks |
| --- | --- | --- |
| T1 | seconds | DRC, open connections, length/delay, skew groups, spacing |
| T2 | minutes | reference plane, via stub, crosstalk screen, decoupling, FPGA pin/bank/clock |
| T3 | hours | field solver on selected nets |

It is a screening tool, not a signal-integrity sign-off. It does not route or
edit boards.

Status: planning finished, no code yet. See docs/STATUS.md.

## Working on this repo

Development runs in step-sized Claude Code sessions. Start with
docs/CONTINUE.md; rules are in CLAUDE.md.

## License

Copyright (C) 2026 Mustafa Keceli.

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU Affero General Public License, version 3, as published
by the Free Software Foundation. It is distributed WITHOUT ANY WARRANTY. See
[LICENSE](LICENSE).

Using skewgate inside a product or service whose source you do not want to
publish under the AGPL requires a commercial license from the copyright
holder. Contact: github.com/muskec06.
