# Workflows: running skewgate on every board save

skewgate reads a board file and prints one short report. It never edits the board.
Results are screening against the limits in constraints.yaml, not sign-off.

## What each tier needs

| Tier | Typical time | Needs | Gives |
| --- | --- | --- | --- |
| 1 | seconds | board file | open nets, delay windows, skew, pair skew, clock-to-strobe lag, parallel spacing |
| 2 | under 5 min | tier 1 + stackup and plane nets in constraints.yaml; `kicad-cli` optional (adds KiCad DRC) | KiCad DRC, reference planes, layer roles, return vias, via stubs, decoupling, crosstalk, FPGA pins (with an XDC or LPF) |
| 3 | seconds to minutes | tier 2; `openEMS` only with `t3: {openems: true}` | section solves: impedance, differential impedance, via-stub resonance; see [t3.md](t3.md) |

Output of every run: `out/summary.txt` and `out/findings.json` (rule, net or refdes, x/y/layer,
measured value, limit and its source). Exit code 0: no errors, 1: errors, 2: could not run.

## KiCad (direct)

```bash
uv run skewgate watch board.kicad_pcb --tier 1 --constraints constraints.yaml
```

Leave it running next to KiCad: every save of the .kicad_pcb (or of constraints.yaml) reruns
the checks once the file has stopped changing. The first run prints the full summary; every
later run prints only what changed since the previous run (`since last run: N new, N gone,
N changed, N same`, then one line per new, gone or changed finding, as `skewgate diff`).
`--full` prints the full summary on every run as well; out/ always holds the full report.
At `--tier 3`, unchanged sections come from `out/cache/t3` (`--no-cache` solves all again).
Jump to the x/y/layer of a finding, fix, save.
To let KiCad's own DRC enforce part of the limits while routing:

```bash
uv run skewgate constraints emit-kicad constraints.yaml --board board.kicad_pcb --out board.kicad_dru
```

Written as rules: net-class widths, clearances, vias and pair gaps, `min_gap`, delay windows, `max_skew` of groups
without `relative_to`, and with `--board` skew against a strobe or clock and pair skew where KiCad measures the same
(below). The other limits become comments; the output line counts them. With `--board` the limits of the included
packs are added for the nets of that board; without it the output line names the packs that are missing. Keep `skewgate watch` for those.

Delay and skew limits are written in ps. KiCad 10 applies a rule in ps only to nets whose net class has a tuning
profile with time-domain tuning (Board Setup); on other nets the rule does nothing, and KiCad does not say so
(D-162). With `--board`, `emit-kicad` reads the `.kicad_pro` beside the board: when nets of a rule in ps have no
profile, the output warns and a comment above the rule counts them (D-179). For a project from before KiCad 10: save it
once in KiCad 10, run `constraints kicad-pro --apply` (below), then emit again. KiCad 9 ignores the whole file when it holds a limit in ps. KiCad also ignores a
rules file with a syntax error without a message: after editing the file by hand, check it in Board Setup.

`skewgate constraints kicad-pro constraints.yaml --board board.kicad_pcb` writes those profiles for the net classes of
constraints.yaml: dry run by default, `--apply` changes the .kicad_pro and keeps a .bak. Close the project in KiCad
first. The profiles are named "skewgate <class>"; your own profiles, and classes that name one, stay as they are.
What to know (D-165):

- The project must have been saved once in KiCad 10. In an older file KiCad drops the profiles without a message, so
  they are not written and the output says so.
- A profile holds one speed per layer, for the class's track width (or pair width and gap); traces of another width
  are timed with that same speed. With matching widths KiCad and skewgate agreed within 0.21 ps on 20 DDR3 nets of
  artix-dc-scm (153 to 219 ps).
- Where several patterns match a net, KiCad takes the class with the lowest priority number. New classes go in front of
  yours, the most specific pattern first; the order of your own classes stays.
- A class has one profile: give pairs a class of their own.

With `--board`, skew against a strobe or clock and pair skew become KiCad rules too, where KiCad measures the same
quantity as `t1.skew` (D-166); 8 rules on zynq7035-som. The rest stays a comment that gives the reason: a net with more
than two pads, a path through net ties or series resistors, package delay that is not on the pads (KiCad: die delay), pair names other than
P/N or +/-. How KiCad's result differs:

- It compares each net with the longest net of the set, not with the strobe. When a net is too long it lists the shorter
  ones, the strobe among them; two nets that are each within the limit of the strobe can be flagged against each other.
- It applies one skew rule per net, the last that matches. skewgate therefore gives a strobe pair to its lane rule and
  leaves the pair skew to `t1.pair_skew`. Another skew rule of your own on these nets takes them out of the lane rule.
- All nets of a lane need a tuning profile, and the speeds must be the same as skewgate's (profiles by `kicad-pro`).

Keep the project's `.kicad_pro` and `.kicad_dru` next to the board file: `kicad.drc` judges by them. Without its rules
file zynq7035-som gives 1278 DRC findings instead of 507 (docs/triage/kicad-10.md).

A `package_delays` file that constraints.yaml names but that does not exist keeps every delay limit on nets of that FPGA
out of the rules: the file and the output line name it. Delay windows (KiCad, Altium) and matched lengths (Altium) are
left out as well where the package delay is not on the pads, because these tools would judge the routed track alone (D-169).

## Altium, Cadence, Xpedition and others (IPC-2581)

1. Add an IPC-2581 output (rev B or C, units mm or inch) to the tool's output job, written
   into the project folder, for example `export/board.xml`.
2. Write a constraints file from it; the memory's lanes and commands come from its balls, whatever the nets are called:

```bash
uv run skewgate constraints init export/board.xml --out constraints.yaml
```

3. Watch that file:

```bash
uv run skewgate watch export/board.xml --tier 1 --constraints constraints.yaml
```

Reports, the page and `diff` name copper layers as the file does. constraints.yaml takes the file's names or KiCad's
(by stack order F.Cu, In1.Cu, ..., B.Cu), which `init` writes and findings.json keeps (D-047, D-263).
Places are those of the file, y pointing up, in mm, inch or mil as the file is written; findings.json keeps mm with y pointing down and
says how to turn them in `file_axes` (D-266). An origin set inside the other tool is not in the file. KiCad's DRC is left out. Give by hand what `init` names under
`fill:`. Tried on a DDR3 board that Allegro wrote (docs/triage/blind-runs.md), not on one from Xpedition. Not in IPC-2581: die
lengths and pin functions (`fpga.package_delays` or `pinout` gives them, docs/constraints.md) and net classes. Pour the copper areas and enter the
stackup before the export: KiCad leaves out areas that are not filled and makes up a stackup that is missing (D-257).
Negative planes are read when their thermal reliefs are in the file; without them the report names the plane and does not judge what
may be joined on it (D-260). Positive planes are the safer export.

For Altium's online DRC, generate rules and import them (PCB Rules and Constraints Editor, right-click, Import Rules):

```bash
uv run skewgate constraints emit-altium constraints.yaml --board export/board.xml --out board.RUL --ps-per-mm 6.6
```

`--ps-per-mm` converts delay limits into the lengths Altium rules take; use the value of
the board's routing layers (`skewgate lengths` prints delay and length per net; add `--constraints` when the file sets solder_mask). The .RUL
output is experimental until confirmed by an Altium import (D-048); its header lists the
limits it cannot express. `--board` adds the limits of the included packs; skew against a strobe or clock is written
as matched lengths that include it.

## CI

Run tier 1 (and tier 2 when the time allows) on every commit that touches the board:

```bash
uv run skewgate check board.kicad_pcb --tier 2 --constraints constraints.yaml --out out
```

Fail the job on any exit code but 0 and keep `out/` as a build artifact. Tests that need
`kicad-cli` or openEMS skip when those are missing, so CI runners without them still work.

Once the findings of a board are reviewed, keep the review in a triage file (a `findings` list
of rule, subject, verdict true/false/undecided and reason, as in docs/triage/hdi-fixture.yaml)
and run with `--baseline triage.yaml`. `skewgate triage init out/findings.json --out triage.yaml`
starts the file with every finding as an `undecided` row (kicad.* left out); after a board change
`skewgate triage update out/findings.json triage.yaml` appends new findings as `undecided`, keeps
every verdict and lists rows the run no longer reports (D-090). The summary then ends with verdict counts and problems;
the exit code is 1 on a finding triaged false, an untriaged (new) finding or a true row the run
no longer reports, 0 otherwise, 2 when the board, constraints or triage file cannot be read.
KiCad DRC findings (kicad.*) are skipped (D-086). skewgate's own CI runs tiers 1-3 on the
committed HDI fixture this way (.github/workflows/ci.yml); for a saved findings.json,
`python3 scripts/compare_triage.py out/findings.json triage.yaml` does the same comparison.

### A pass that means something

Exit code 0 says that no error was found, also when the main check had nothing to work with. Two options turn such a pass into exit code 3
(D-316); errors stay 1 and a run that fails stays 2:

```bash
uv run skewgate check board.kicad_pcb --tier 2 --constraints constraints.yaml --fail-on-missing --require t1.skew
```

- `--fail-on-missing`: the report has a `MISSING:` line (no stackup, no filled zones, no package delays or data rate where findings rest on them).
- `--require <check>`, repeatable: the check was skipped, its tier was not run or, for t1.skew, a group of the constraints meets no net, as after
  nets were renamed. `kicad.drc` makes a runner without `kicad-cli` fail.

Lines that start with `INCOMPLETE:` at the end say why. The Action has the inputs `fail-on-missing: "true"` and `require: "t1.skew t2.impedance"`;
`fail-on: never` does not turn them off.

### Review a board change

Keep the findings.json of the run before the change and compare it with the run after:

```bash
uv run skewgate diff old/findings.json out/findings.json --out out/diff.md
```

Findings are matched by rule, subject and layer and listed as new, gone or changed (the measured
value moved more than 1 % or the severity changed); the rest count as same (D-098). The text goes
to the terminal (exit 0); `--out` also writes a markdown table to paste into a review comment.
`skewgate check ... --html out/report.html --baseline triage.yaml --previous old/findings.json`
puts the same into the HTML report: a verdict column (true, false, undecided, untriaged; `-` for
kicad.*), a change column (new, changed) and header lines with the baseline result, the diff
counts and the gone findings (D-099). The Action takes `previous:` for its report.html.

### GitHub Action

The repository root holds a composite action (`action.yml`). In a board repository:

```yaml
name: board-checks
on: [push, pull_request]
jobs:
  skewgate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: <owner>/skewgate@<ref>
        with:
          board: hw/board.kicad_pcb
          constraints: hw/constraints.yaml
          tier: "2"
          fail-on: errors   # or "never": report only, fail only when skewgate cannot run
          baseline: hw/triage.yaml   # optional: fail on false, untriaged or missed findings
          previous: old/findings.json   # optional: report.html marks new and changed findings
          compare-base: "true"   # optional: on a pull request, diff against the base commit
          fail-on-missing: "true"   # optional: fail when the report has a MISSING line
          require: "t1.skew"   # optional: fail when one of these checks did not run
```

With `compare-base: "true"` on a pull_request event the Action first runs the same board, constraints
and tier as they are on the pull request's base commit (a temporary git worktree; the base is fetched
when the checkout is shallow), then the head run with that result as `previous`: the job summary ends
with the `skewgate diff` lines and report.html marks new and changed findings (D-102). A base that
cannot be run (board not there yet, commit not reachable) adds a note, never a failure. Locally:
`python -m skewgate.ci --board ... --base-ref origin/main`. skewgate's own CI does this for the HDI
fixture against the previous commit.

The job summary shows the text summary; the artifact `skewgate-report` holds findings.json,
summary.txt and a self-contained report.html.
