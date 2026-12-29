# skewgate — Project Document

> Planning: claude.ai chat, 8 December 2026. Update this file when the plan changes.

## 1. Summary

skewgate checks FPGA + DDR boards designed in KiCad 10. It compiles vendor
guidelines into constraints, runs checks in three speed tiers and prints one
short report with a CI exit code.

Thesis: frontier LLMs can drive ECAD tools, but public tests show they are
slow and expensive at routing and fail exactly on high-speed rules. In
Quilter's 62-hour GPT-6 Astra run on an 8-layer i.MX 8M Mini + LPDDR4 board
(Altium, autorouter off) the DDR routing failed its delay and skew rules,
thousands of segments landed on layers reserved for ground and power, 21 of
1,109 connections stayed open and API usage cost about 2,900 USD. Each of
those would be caught in seconds by a check that runs on every edit. So the
LLM should produce constraints and interpret findings, and deterministic code
should measure the board.

## 2. Users

- First user: the owner, on own FPGA + DDR designs.
- Target: small hardware teams and freelance designers using KiCad for boards
  with BGA FPGAs/SoCs and DDR3/DDR4 memory, who cannot afford commercial SI
  tools for every iteration.

## 3. Scope

| In scope | Out of scope |
| --- | --- |
| Reading .kicad_pcb, stackup, netlist, FPGA pin files (XDC) | Routing, placement, editing copper |
| Constraint files and rule packs (DDR3, DDR4, FPGA families) | Schematic capture, BOM |
| Tiered checks, findings JSON, short text summary, CI exit code | SI sign-off, IBIS/eye-diagram simulation |
| Field-solver runs on selected nets via openEMS (T3) | Native Altium/Cadence file formats (.PcbDoc, .brd) |
| Other ECAD tools through IPC-2581 and generated rule files (phase 6) | ECAD plugins or panels (only after proven demand) |

## 4. Pipeline

```
guidelines ─┐
netlist/XDC ─┼─> constraint compiler ─> T1 ─┐
board+stackup┘   (constraints.yaml →        T2 ─┼─> findings.json + summary ─> fix ─> rerun
                  KiCad rules, net classes) T3 ─┘
```

| Tier | Budget | Runs | Checks |
| --- | --- | --- | --- |
| T1 | seconds | every edit | open connections, length/delay, skew groups, spacing |
| T2 | minutes | every commit | KiCad DRC, layer role, reference-plane crossing, via stub, crosstalk screen, decoupling count, FPGA pin/bank/clock |
| T3 | hours | before fabrication | field solver on selected nets (impedance, coupling) |

## 5. Modules

| Module | Content | Phase |
| --- | --- | --- |
| skewgate/board | s-expression parser, board model (stackup, nets, tracks, vias, pads, zones) | 0 |
| skewgate/report | Finding model, JSON writer, summary printer, exit codes | 0 |
| skewgate/checks/t1 | fast checks | 1 |
| skewgate/constraints | constraints schema, rule packs, KiCad rule emitter | 2 |
| skewgate/checks/t2 | geometry and pin checks | 3 |
| skewgate/eval | seeded-fault evaluation on reference boards | 4 |
| skewgate/checks/t3 | openEMS wrapper | 5 |

## 6. Phases and steps

Step files exist for phases 0 and 1. The gate step of each phase writes the
step files of the next phase from this list.

| Phase | Name | Steps |
| --- | --- | --- |
| 0 | Foundation | skeleton; board reader; findings and report; fixture boards; gate |
| 1 | T1 fast checks | KiCad DRC wrapper; connectivity; length and delay; skew groups; spacing; gate |
| 2 | Constraint compiler | constraints schema; .kicad_dru emitter; net classes and tuning profiles; DDR3 + Artix-7 rule packs; gate |
| 3 | T2 checks | layer role + reference plane; via stub; crosstalk screen; decoupling count; FPGA pin/bank/clock from XDC; gate |
| 4 | Reference board | choose an open Artix-7 + DDR3 board (license check); run and triage; seeded-fault evaluation; gate: zero false alarms, full run under 5 min |
| 5 | T3 + DDR4 | openEMS wrapper; net selection; DDR4 rule pack; 10–12 layer board; gate |
| 6 | ECAD interop | IPC-2581 reader into the same board model; equivalence test against the KiCad reader; Altium rule-file emitter from constraints.yaml; export/watch workflow docs; gate |
| 7 | Product | HTML report, GitHub Action, docs, packaging, pricing/licensing decision |
| 8 | Field validation | pack source check; tool environment; close open gates (+ coupled-line solver); third board; gate |
| 9 | Accuracy | crosstalk screen calibration; segment impedance targets; broadside coupling solve; HDI board; gate |
| 10 | Coverage | differential impedance solve; outer-layer broadside solve; synthetic HDI fixture board; gate |
| 11 | Solver reach | T3 budget per section kind; via-stub resonance solve; KiCad-loadable fixture output; gate |
| 12 | Hardening | via kind from span in the KiCad reader; crosstalk screen calibration per w/h band; tier run-time record; gate |
| 13 | Release readiness | user docs for T3 kinds, calibration and run times; version 0.1.0 + CHANGELOG + wheel install test; CI end-to-end on the HDI fixture; gate |
| 14 | Coverage II | single-ended impedance on inner layers (own 2D solver); crosstalk summed over aggressors; `check --baseline` triage comparison; gate |
| 15 | Workflow | return-path via check at reference-plane changes (T2); `triage init/update`; parallel T3 sections; gate |
| 16 | Review speed | kicad-cli DRC concurrent with own T1 checks; `skewgate diff`; HTML report with verdicts and new marks; gate |
| 17 | Review in CI | version 0.2.0 + review guide; Action diff against the pull request base; faster t2.via_stub on large boards; gate |
| 18 | Speed II | net items built once in every check; T3 result cache for unchanged sections; diff output in `watch`; gate |
| 19 | Repeatability | repeatable openEMS values (fixed thread count); T3 cache in `watch` + cleanup; version 0.3.0; gate |
| 20 | Transparency | "not checked" list in summary and HTML; measurement method per finding; run times after the openEMS change; gate |
| 21 | Onboarding | `constraints init` skeleton from the board and rule packs; `skewgate explain`; tested quick start; gate |
| 22 | Onboarding II | init on sheet-path net names; `init --compare` against a hand-written file; `skewgate doctor`; gate |
| 23 | Second FPGA vendor | Lattice ECP5 DDR3 pack (x16 L/U lanes); init picks it; butterstick constraints from the pack, same findings; gate |
| 24 | ECP5 pins | ECP5 family pack (VCCIO per IO_TYPE, FPGA-TN-02032); LPF reader for t2.fpga_pins; butterstick fpga entry and init; gate |
| 25 | Two ranks | second-rank groups on butterstick (per-group endpoints, pack limits); init per-rank endpoints; branch delay per rank on shared nets; gate |
| 26 | Fly-by | synthetic fly-by fixture board; per-device groups and endpoints from init; CK-to-DQS per device (limit only where cited); gate |
| 27 | Fly-by II | a public fly-by board (or the recorded search); CK-to-DQS for the ddr4 pack (cited or note only); per-device summary in the report; gate |
| 28 | DIMM and naming | `_T`/`_C` pair names in pair skew and clock lag; cited DIMM windows chosen per board (init from the socket); verdicts on zynq7035-som (length-reading spread explained); gate |
| 29 | Outer-layer delay | solder mask in the 2D solver; solved single and pair speeds on outer layers in the delay model within the T1 budget; public boards re-screened; gate |
| 30 | Stackup tolerance | mask data from constraints.yaml; delay findings that flip within the mask tolerance marked; solved speed in KiCad tuning profiles and the crosstalk screen; gate |
| 31 | Release 0.4.0 | cited edge rate for the crosstalk screen or the recorded search; user documents against the current output; version 0.4.0; gate |
| 32 | Crosstalk along the route | coupled noise per piece of the route in T2 and T3, trial on the real boards; pack limits in the emitted KiCad/Altium rules (`--board`); gate |
| 33 | Rules in KiCad | KiCad 10 in the container; tuning profiles in the project file; pair skew and strobe skew as KiCad rules; gate |
| 34 | Release 0.5.0 | missing package data in emitted rules; class priority in the reader; crosstalk along one path on nets with three pads; version 0.5.0; gate |
| 35 | Field validation II | first run on a public board the tool has not seen; its triage and the causes fixed; shorter gate reruns; gate |
| 36 | One signal, Zynq pins | coupled noise and stubs on nets joined by resistors and ties; I/O pack for Zynq-7000; KiCad rules for older projects; gate |
| 37 | Release 0.6.0 | faster crosstalk solve; DCI reference pins are no ports; version 0.6.0; gate |
| 38 | Solve instead of screen | own solve for outer-layer impedance; solved crosstalk in tier 2; crosstalk on branched nets; gate |
| 39 | Every section solved | no budget for own solves; pair impedance under solder mask; version 0.7.0; gate |
| 40 | Solved on every change | impedance solves in tier 2; crosstalk under solder mask; triage files that match the run; gate |
| 41 | Tolerance and ranking | impedance over the mask's range; coupled noise listed without a limit; version 0.8.0; gate |
| 42 | What would meet the limit | width and gap that meet the limit, in the finding; one line per cause; gate |
| 43 | Planes as filled | zone fills read; reference plane, open nets and return vias on them; gate |
| 44 | Release 0.9.0 | copper named in the gap; map of the findings in report.html; version 0.9.0; gate |
| 45 | Sound input | stale fills reported; planes in init from the fills; mask on broadside pairs; gate |
| 46 | Planes to act on | vias that form a slot named; IPC-2581 planes as filled; shorter gate chain; gate |
| 47 | UltraScale+ | I/O standards, init, a board or fixture; gate |
| 48 | Release 0.10.0 | all 7-series parts in init; version 0.10.0; gate |
| 49 | Blind runs | first round on unseen boards; fixes (02a-02c); second round with numbers; lanes from the memory's balls (03b, 03c); faster T1 (03d); gate |
| 50 | Third round, release 0.11.0 | resistor arrays; third blind round; fixes and version 0.11.0; gate |
| 51 | DDR4 and x8 by the balls | ball tables for DDR3 x8, DDR4 x16 and x8; fourth blind round; gate |
| 52 | LPDDR4 | pack from UG583; init by names and balls; fifth blind round; gate |
| 53 | PolarFire and an LPDDR4 board | pack from Microchip's guide; polarfire-som here; triage; gate |
| 54 | PolarFire DDR and 0.12.0 | DDR3 and DDR4 packs; room in the gate chain; release 0.12.0; gate |
| 55 | Other FPGA makers | sources; packs; sixth blind round; gate |
| 56 | What the report says first | own findings apart from KiCad's; cited before guessed; release 0.13.0; gate |
| 57 | Measured without a limit | via stubs and return vias listed; init's to-do; second look; gate |
| 58 | What the reader leaves out | unread copper named, then read; two readers on public boards; gate |
| 59 | Files from other tools | IPC-2581 from Altium and Cadence; a DDR3 board from such a file; gate |
| 60 | Everyday use with other tools | faster IPC-2581 files; layer names of the file; pin functions from the package file; gate |
| 61 | Places, sizes, release | coordinates of the file; large boards; version 0.17.0; gate |
| 62 | Honest connections | areas without a fill; net names as shown; version 0.18.0; gate |
| 63 | Copper that leads nowhere | track stubs; public boards; version 0.19.0; gate |
| 64 | How close to the limit | margins of tier 1; of tier 2, in the page; version 0.20.0; gate |
| 65 | Files without a DRC | shorts; public boards; version 0.21.0; gate |
| 66 | Copper where the file has it | shifted pads and rings for every check; drawn pads in t1.short; version 0.22.0; gate |
| 67 | Nothing left unread | padstacks; back drills; copper without a net; version 0.23.0; gate |
| 68 | Faster on large boards | what touches; the slowest checks; a shorter gate chain; version 0.24.0; gate |
| 69 | Pads that meet, files read faster | joints of pads by their shapes; faster reading; version 0.25.0; gate |
| 70 | Corners of IPC-2581 pads | corner radii from the file; version 0.26.0; gate |
| 71 | First processor family: STM32MP | sources; limits in length; packs; public boards; version 0.27.0; gate |
| 72 | Second processor family: TI AM6x | sources; packs; public boards; version 0.28.0; gate |
| 73 | The right limits | the memory's own controller; LPDDR5 and DDR5 sources; a pack; version 0.29.0; gate |
| 74 | Pilot: Marble | a real board; its history; reports that say what the file lacks; version 0.30.0; gate |
| 75 | The memory's data rate | limits of the rate in use for DDR3 and DDR4; init asks; version 0.31.0; gate |
| 76 | A pass that means something | exit code 3 on request; version 0.32.0; gate |

Board ladder: 6–8 layer Artix-7 + DDR3 first, then 10–12 layer with DDR4,
HDI last. Layer count is not the hard part; the constraints are.

## 7. Working with Altium and other ECAD tools

Decision: a file-based feedback loop, no plugin (D-013, D-014).

| Order | Path | When | Notes |
| --- | --- | --- | --- |
| 1 | Open the .PcbDoc in KiCad, save as .kicad_pcb, run skewgate | today, no code | stackup dielectric values and rules may not survive the import; verify the stackup by hand |
| 2 | IPC-2581 export read by skewgate | phase 6 | one reader covers Altium, Cadence and Xpedition; checks stay unchanged |
| 3 | Rule file generated from constraints.yaml and imported into the ECAD tool | phase 6 | the tool's own online DRC then enforces length and skew while routing |
| 4 | Thin plugin: export, run, findings panel, jump to location | not planned | Windows-only, per-version upkeep; revisit when paying users ask |

Daily loop with paths 2 and 3: the designer routes in the ECAD tool and
exports IPC-2581 into the project folder with one output job; skewgate runs
T1 on the new file (watch mode or commit hook); the summary and findings.json
give net, layer, x/y, measured value and limit; the designer goes to the
coordinate, fixes and exports again. The AI interprets and ranks findings; it
does not touch the board.

Consequence for the code from phase 0 on: checks use only the board model;
nothing outside skewgate/board/ may depend on a file format.

## 8. Nearby tools

- Quilter: autonomous layout (commercial). skewgate does not compete on routing.
- fabgate: pre-fabrication quality gate for KiCad with CI exit codes (general purpose).
- pcbsight: PCB review for AI agents on .kicad_pcb (connectivity, clearance, current).
- Difference: FPGA + DDR specific checks (delay/skew, reference plane,
  pin/bank/clock) and constraints generated from vendor guidelines.

## 9. Licensing

- Code: AGPL-3.0-only, copyright Mustafa Keceli (D-002).
- Commercial licenses are sold separately by the copyright holder. To keep
  that possible the owner must hold all copyright: no external contributions
  without a signed CLA (CONTRIBUTING.md) and no GPL code linked in (D-003).

## 10. Risks

| Risk | Mitigation |
| --- | --- |
| False alarms destroy trust | Phase 4 gate: zero false alarms on a known-good board |
| KiCad 10 file format changes | own parser with fixture tests per KiCad version |
| Users read a pass as sign-off | wording rule in CLAUDE.md; report states what was not checked |
| No hardware to validate against | open reference boards that are known to work; seeded faults |
| kicad-cli missing in CI/dev container | `kicad` marker, tests skip; own checks do not depend on it |
