# External tools

skewgate runs without them; they enable the `kicad` tests, the kicad.drc check and the
reader-equivalence test (kicad-cli), and T3 / the `slow` tests (openEMS). Both are GPL and
are only run as subprocesses (D-054).

| Tool | Version | Install |
| --- | --- | --- |
| kicad-cli | 9.0.9 (official PPA `ppa:kicad/kicad-9.0-releases`, Ubuntu 24.04) | `bash scripts/install_tools.sh` |
| openEMS | v0.37.0 (source build, `thliebig/openEMS-Project`) into /opt/openEMS | same script |

Cloud environment: the environment setup script runs
`if [ -d skewgate ]; then bash skewgate/scripts/install_tools.sh; fi`, then
`bash scripts/setup.sh` reports both tools at the start of every session.

Known KiCad 9.0.9 IPC-2581 export quirks (D-056):
- net names that clash with a layer or spec name get `_<n>` appended (the reader undoes it);
- the dielectric stack is written shifted by one (silkscreen counted as the first dielectric,
  the last dielectric dropped), so via lengths from an exported file can be short;
- a large board (artix-dc-scm) takes over 10 minutes to export.
