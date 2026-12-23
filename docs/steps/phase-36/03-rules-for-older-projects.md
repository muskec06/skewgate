# 03 — KiCad rules for projects saved before KiCad 10

**Goal:** an emitted skew rule never stays silent without the user knowing. Seen in 35/03: on zynq7020-som (KiCad 9
project) KiCad 10's DRC reports nothing for a skew limit in ps, because the project has no tuning profile; with a limit
in mm it compares.

**To do**
- `constraints emit-kicad --board`: when the project beside the board has no profile for the nets of a rule, say so in the
  output and in the file's comment. Consider a limit in mm where all nets of the set run at one speed (same layers).
- Test with kicad-cli on a small fixture: rule in ps with and without profile, rule in mm.
- docs/workflows.md: what to do with an older project (save once in KiCad 10, run `kicad-pro --apply`).

**Done when:** tests pass with kicad-cli 10; pushed.

**Out of scope:** writing a KiCad 10 project from an older one.
