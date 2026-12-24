#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# Download the reference boards listed in boards/README.md at their pinned commits
# into boards/<name>/ (not committed: large files; see D-035). A project's own rules file
# (.kicad_dru) belongs to the board: without it KiCad's DRC judges by other limits (D-164).
set -euo pipefail
cd "$(dirname "$0")/.."

fetch() {  # name url commit files...
  local name=$1 url=$2 commit=$3; shift 3
  local dir="boards/$name"
  local f missing=0
  for f in "$@"; do [ -f "$dir/$(basename "$f")" ] || missing=1; done
  if [ "$missing" = 0 ] && [ -f "$dir/.commit" ] && [ "$(cat "$dir/.commit")" = "$commit" ]; then
    echo "$name: up to date ($commit)"; return
  fi
  local tmp; tmp=$(mktemp -d)
  git -C "$tmp" init -q
  git -C "$tmp" remote add origin "$url"
  # only the named files are downloaded: some of these repositories have hundreds of MB
  git -C "$tmp" fetch -q --depth 1 --filter=blob:none origin "$commit"
  GIT_LFS_SKIP_SMUDGE=1 git -C "$tmp" checkout -q FETCH_HEAD -- "$@"
  mkdir -p "$dir"
  for f in "$@"; do cp "$tmp/$f" "$dir/"; done
  echo "$commit" > "$dir/.commit"
  rm -rf "$tmp"
  echo "$name: fetched $commit"
}

fetch artix-dc-scm https://github.com/antmicro/artix-dc-scm b9856f78179fce0739a4955dd4ed5f912619efe6 \
  artix-dc-scm.kicad_pcb artix-dc-scm.kicad_pro LICENSE README.md
fetch data-center-dram-tester https://github.com/antmicro/data-center-dram-tester e7c85ebc9eb35645a6c467b0362270a5792d2726 \
  data-center-rdimm-ddr4-tester.kicad_pcb data-center-rdimm-ddr4-tester.kicad_pro \
  data-center-rdimm-ddr4-tester.kicad_dru LICENSE README.md
fetch butterstick https://github.com/butterstick-fpga/butterstick-hardware 0694ddfa9824a07f0c6c6981186e45f80187659c \
  hardware/ButterStick_r1.0/ButterStick.kicad_pcb hardware/ButterStick_r1.0/ButterStick.kicad_pro LICENSE README.md
fetch zynq7035-som https://github.com/yangbrea/zynq7035-hardware 793bfe36fdf8b492f1cf7e16afc5c89b72594aef \
  som/XC7Z035.kicad_pcb som/XC7Z035.kicad_pro som/XC7Z035.kicad_dru LICENSE README.md THIRD_PARTY.md
fetch zynq7020-som https://github.com/pinguz97/Zynq-SoM ad96951a225fbf9f263b555ef070a536b09ff710 \
  Zynq_SoM.kicad_pcb Zynq_SoM.kicad_pro Zynq_SoM.kicad_dru LICENSE README.md
fetch polarfire-som https://github.com/antmicro/polarfire-som 1c787f6b8bb91cfc65c87a11866b2d13cb3f11a0 \
  polarfire-som.kicad_pcb polarfire-som.kicad_pro polarfire-som.kicad_dru LICENSE README.md
