#!/usr/bin/env bash
# Step 2 (runs inside the container): configure and compile ChampSim with the
# DPC-4 single-core full-bandwidth baseline (Berti at L1D, Pythia at L2).
set -euo pipefail

CONFIG=${1:-dpc4/1C.fullBW.baseline.json}
JOBS=${JOBS:-4}

cd /sim/ChampSim
echo "== date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "== ChampSim commit: $(git rev-parse HEAD)"
echo "== working tree changes: $(git status --porcelain --untracked-files=no | wc -l)"
echo "== configuration: $CONFIG"
echo "== prefetcher / replacement / bandwidth lines in the configuration:"
grep -nE '"(executable_name|prefetcher|replacement|branch_predictor|channels|data_rate|mtps|speed|frequency)"' "$CONFIG" || true

./config.sh "$CONFIG"
make -j"$JOBS"

echo "== binaries:"
ls -l bin/
echo "== STEP 2 DONE"
