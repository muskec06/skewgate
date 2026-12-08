#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# Install the optional external tools (D-054): kicad-cli 9 (official KiCad PPA) and openEMS
# (built from source into /opt/openEMS). Ubuntu 24.04, run as root, idempotent. Both tools
# are GPL and are only ever run as subprocesses. Log: /tmp/install_tools.log.
set -euo pipefail
LOG=/tmp/install_tools.log
export DEBIAN_FRONTEND=noninteractive
if ! command -v kicad-cli >/dev/null 2>&1; then
  add-apt-repository -y ppa:kicad/kicad-9.0-releases >>"$LOG" 2>&1
  apt-get update -q >>"$LOG" 2>&1
  apt-get install -y -q --no-install-recommends kicad >>"$LOG" 2>&1
fi
echo "install_tools: kicad-cli $(kicad-cli version | head -1)"
if [ ! -x /opt/openEMS/bin/openEMS ]; then
  apt-get install -y -q build-essential cmake git libhdf5-dev libvtk9-dev libboost-all-dev \
    libcgal-dev libtinyxml-dev qtbase5-dev libvtk9-qt-dev python3-numpy python3-matplotlib \
    cython3 python3-h5py >>"$LOG" 2>&1
  mkdir -p /opt/src
  [ -d /opt/src/openEMS-Project ] || git clone --depth 1 --recursive \
    https://github.com/thliebig/openEMS-Project.git /opt/src/openEMS-Project >>"$LOG" 2>&1
  (cd /opt/src/openEMS-Project && ./update_openEMS.sh /opt/openEMS) >>"$LOG" 2>&1
fi
ln -sf /opt/openEMS/bin/openEMS /usr/local/bin/openEMS
echo "install_tools: openEMS at /opt/openEMS/bin/openEMS"
