#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# Idempotent session setup. Short output; full log in /tmp/setup.log.
set -uo pipefail
cd "$(dirname "$0")/.."
# Quiet a uv deprecation warning in some containers.
if [ -n "${UV_NATIVE_TLS:-}" ]; then export UV_SYSTEM_CERTS="$UV_NATIVE_TLS"; unset UV_NATIVE_TLS; fi
LOG=/tmp/setup.log
: > "$LOG"
if ! command -v uv >/dev/null 2>&1; then
  echo "setup: uv missing (install: https://docs.astral.sh/uv/)"; echo "setup: FAIL"; exit 1
fi
if uv sync >>"$LOG" 2>&1; then echo "setup: uv sync ok ($(uv run python --version 2>&1))"
else echo "setup: uv sync failed, see $LOG"; tail -5 "$LOG"; echo "setup: FAIL"; exit 1; fi
if command -v kicad-cli >/dev/null 2>&1; then
  kicad=$(kicad-cli version 2>/dev/null | head -1)
  echo "setup: kicad-cli $kicad found"
  case "$kicad" in [5-9].*) echo "setup: KiCad 10 needed (D-164): bash scripts/install_tools.sh" ;; esac
else echo "setup: kicad-cli not found (tests marked 'kicad' will skip)"; fi
if command -v openEMS >/dev/null 2>&1; then echo "setup: openEMS found"
else echo "setup: openEMS not found (T3 / 'slow' tests unavailable)"; fi
echo "setup: OK"
