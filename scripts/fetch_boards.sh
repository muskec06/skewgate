#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# Download the reference boards listed in boards/README.md at their pinned commits
# into boards/<name>/ (not committed: large files; see D-035).
set -euo pipefail
cd "$(dirname "$0")/.."

fetch() {  # name url commit files...
  local name=$1 url=$2 commit=$3; shift 3
  local dir="boards/$name"
  if [ -f "$dir/.commit" ] && [ "$(cat "$dir/.commit")" = "$commit" ]; then
    echo "$name: up to date ($commit)"; return
  fi
  local tmp; tmp=$(mktemp -d)
  git -C "$tmp" init -q
  git -C "$tmp" remote add origin "$url"
  GIT_LFS_SKIP_SMUDGE=1 git -C "$tmp" fetch -q --depth 1 origin "$commit"
  git -C "$tmp" checkout -q FETCH_HEAD
  mkdir -p "$dir"
  for f in "$@"; do cp "$tmp/$f" "$dir/"; done
  echo "$commit" > "$dir/.commit"
  rm -rf "$tmp"
  echo "$name: fetched $commit"
}

fetch artix-dc-scm https://github.com/antmicro/artix-dc-scm b9856f78179fce0739a4955dd4ed5f912619efe6 \
  artix-dc-scm.kicad_pcb artix-dc-scm.kicad_pro LICENSE README.md
