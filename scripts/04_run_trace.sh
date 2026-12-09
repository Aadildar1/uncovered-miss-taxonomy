#!/usr/bin/env bash
# Run one DPC-4 trace through a ChampSim binary and save its output.
# Works the same on a laptop (inside the container) and on a GitHub runner.
#
#   BIN=path/to/binary TRACE=SPEC17/xyz.champsimtrace.xz OUT=results/raw \
#   WARMUP=50000000 SIM=200000000 scripts/04_run_trace.sh
#
# The trace is downloaded to TRACE_DIR and deleted afterwards unless KEEP_TRACE=1,
# so disk use stays at one trace at a time.
set -euo pipefail

BASE=${BASE:-https://traces.rbera.com/dpc4}
: "${BIN:?set BIN to the ChampSim binary}"
: "${TRACE:?set TRACE to a path from configs/dpc4_manifest.txt}"
OUT=${OUT:-results/raw}
TRACE_DIR=${TRACE_DIR:-/tmp/traces}
WARMUP=${WARMUP:-50000000}
SIM=${SIM:-200000000}
KEEP_TRACE=${KEEP_TRACE:-0}

name=$(basename "$TRACE" | sed -E 's/\.(champsimtrace|champsim|trace)\.(xz|gz)$//')
suite=$(dirname "$TRACE" | tr '/' '_')
config=$(basename "$BIN")
mkdir -p "$OUT" "$TRACE_DIR/$(dirname "$TRACE")"
local_trace="$TRACE_DIR/$TRACE"
log="$OUT/${suite}__${name}__${config}.txt"

[ -s "$local_trace" ] || wget -q -c -O "$local_trace" "$BASE/$TRACE"

{
    echo "== trace: $TRACE"
    echo "== trace bytes: $(stat -c %s "$local_trace")"
    echo "== binary: $config"
    echo "== champsim commit: ${CHAMPSIM_COMMIT:-unknown}"
    echo "== warmup: $WARMUP  simulation: $SIM"
    echo "== host: $(nproc) cpus, started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$log"

start=$(date +%s)
"$BIN" --warmup-instructions "$WARMUP" --simulation-instructions "$SIM" "$local_trace" \
    | grep -v '^Heartbeat' >> "$log"
end=$(date +%s)
echo "== wall seconds: $((end - start))" >> "$log"

[ "$KEEP_TRACE" = 1 ] || rm -f "$local_trace"
echo "wrote $log"
