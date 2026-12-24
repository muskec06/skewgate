#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# ruff + ruff format --check + pyright + fast tests. Logs in /tmp/check-*.log.
set -uo pipefail
cd "$(dirname "$0")/.."
# Quiet a uv deprecation warning in some containers.
if [ -n "${UV_NATIVE_TLS:-}" ]; then export UV_SYSTEM_CERTS="$UV_NATIVE_TLS"; unset UV_NATIVE_TLS; fi
fail=0
step() {  # name, command...
  local name=$1; shift
  local log=/tmp/check-$name.log
  if "$@" >"$log" 2>&1; then echo "$name: ok ($(tail -1 "$log" | cut -c1-80))"
  else echo "$name: FAIL ($log)"; grep -v '^\s*$' "$log" | head -20; fail=1; fi
}
step ruff uv run ruff check --quiet .
step format uv run ruff format --check --quiet .
step pyright uv run pyright
# Test files in three groups side by side (four cores in the container), summed up in one line.
tests() {
  local pids=() i=0 bad=0 dir=/tmp/check-pytest.d; rm -rf "$dir"; mkdir -p "$dir"
  ls -S tests/test_*.py | awk -v d="$dir" '{ print > (d "/" NR % 3) }'
  for i in 0 1 2; do uv run pytest -q -m "$FAST" $(cat "$dir/$i") >"$dir/$i.log" 2>&1 & pids+=($!); done
  for i in "${pids[@]}"; do wait "$i" || bad=1; done
  cat "$dir"/*.log
  tail -qn 1 "$dir"/*.log | awk '{ for (i = 1; i < NF; i++) if ($(i + 1) ~ /^(passed|failed|skipped|deselected|errors?)/) {
    w = $(i + 1); sub(/,/, "", w); n[w] += $i } } END { for (w in n) s = s n[w] " " w ", "; print s "in 3 groups" }'
  return $bad
}
FAST="not slow and not kicad and not package"
step pytest tests
if [ $fail -eq 0 ]; then echo "check: OK"; else echo "check: FAIL"; exit 1; fi
