#!/usr/bin/env bash
# Step 1 (runs inside the container): fetch ChampSim at a fixed commit and
# build its library dependencies with vcpkg.
set -euo pipefail

CHAMPSIM_URL=https://github.com/CMU-SAFARI/ChampSim
CHAMPSIM_COMMIT=6513c5c45212ca677a9f046a51f278a70b0360f0   # master on 2026-12-09

echo "== date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "== compiler: $(g++ --version | head -1)"
echo "== os: $(. /etc/os-release && echo "$PRETTY_NAME")"

cd /sim
if [ ! -d ChampSim/.git ]; then
    git clone "$CHAMPSIM_URL" ChampSim
fi
cd ChampSim
git fetch --quiet origin
git checkout --quiet "$CHAMPSIM_COMMIT"
echo "== ChampSim commit: $(git rev-parse HEAD)"
echo "== commit date:     $(git log -1 --format=%cI)"
echo "== commit subject:  $(git log -1 --format=%s)"

git submodule update --init
vcpkg/bootstrap-vcpkg.sh -disableMetrics
vcpkg/vcpkg install

echo "== JSON configuration files in the repository:"
find . -maxdepth 3 -name '*.json' -not -path './vcpkg/*' -not -path './vcpkg_installed/*' | sort
echo "== prefetcher modules:"
ls prefetcher
echo "== STEP 1 DONE"
