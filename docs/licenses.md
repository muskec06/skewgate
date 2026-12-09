# Runtime dependency licenses

skewgate is AGPL-3.0-only; the owner sells commercial licenses, so every runtime dependency
must be MIT, BSD, Apache-2.0 or PSF (CLAUDE.md). Checked 2026-12-08 from the installed
metadata of `uv export --no-dev` (versions from uv.lock).

| Package | Version | License | Pulled in by |
| --- | --- | --- | --- |
| typer | 0.29.3 | MIT | skewgate |
| pydantic | 2.14.4 | MIT | skewgate |
| pydantic-core | 2.50.5 | MIT | pydantic |
| pyyaml | 6.0.4 | MIT | skewgate |
| numpy | 2.5.5 | BSD-3-Clause (bundled parts: 0BSD, MIT, Zlib, CC0-1.0; permissive, accepted D-064) | skewgate (2D coupled-line solve) |
| annotated-types | 0.8.0 | MIT | pydantic |
| typing-inspection | 0.4.5 | MIT | pydantic |
| typing-extensions | 4.16.0 | PSF-2.0 | pydantic |
| annotated-doc | 0.0.7 | MIT | typer |
| rich | 15.0.0 | MIT | typer |
| markdown-it-py | 4.3.0 | MIT | rich |
| mdurl | 0.1.2 | MIT | markdown-it-py |
| pygments | 2.21.0 | BSD-2-Clause | rich |
| colorama | (Windows only) | BSD-3-Clause | typer |
| shellingham | 1.5.4 | ISC | typer |

shellingham is ISC (permissive, equivalent in effect to MIT/BSD-2); approved by the owner on
2026-12-08 as an exception to the MIT/BSD/Apache-2.0/PSF list (D-052).

Build only (not shipped): hatchling (MIT). External programs, run as subprocesses only and
never linked: kicad-cli (GPL-3.0+), openEMS (GPL-3.0).
