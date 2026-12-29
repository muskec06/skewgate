# 01 — DDR3 limits for the rate in use

**Goal:** a DDR3 board that runs below the highest rate is judged by the limits AMD gives for its rate.

**To do**
- `data_rate` in constraints.yaml: rating of the FPGA, rating of the memory, actual rate.
- UG586 Tables 68 and 69 in rules/ddr3.yaml, compared with the text of the PDF by a program.
- The report names the rate and the limits used, or that the highest rate was taken.
- The pilot board at three rates.

**Done when:** tests pass; pushed.

**Out of scope:** other packs (02); init (03).
