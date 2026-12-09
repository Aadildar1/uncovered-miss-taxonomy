#!/usr/bin/env bash
# Step 3 (runs inside the container): download one small trace and run the
# baseline for a short window. This only proves the pipeline works and gives a
# speed estimate; it is NOT a result.
set -euo pipefail

BASE=https://traces.rbera.com/dpc4
TRACE=${TRACE:-SPEC17/654.roms_s-1021B.champsimtrace.xz}
WARMUP=${WARMUP:-5000000}
SIM=${SIM:-20000000}

mkdir -p /sim/traces/"$(dirname "$TRACE")"
cd /sim/traces
[ -s "$TRACE" ] || wget -q -c -O "$TRACE" "$BASE/$TRACE"
echo "== trace: $TRACE ($(du -h "$TRACE" | cut -f1))"

cd /sim/ChampSim
BIN=$(ls bin/* | head -1)
echo "== binary: $BIN"
echo "== ChampSim commit: $(git rev-parse HEAD)"
echo "== warmup: $WARMUP  simulation: $SIM"

START=$(date +%s)
"$BIN" --warmup-instructions "$WARMUP" --simulation-instructions "$SIM" "/sim/traces/$TRACE"
END=$(date +%s)
echo "== wall time: $((END-START)) s for $((WARMUP+SIM)) instructions"
echo "== STEP 3 DONE"
