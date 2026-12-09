#!/usr/bin/env bash
# One-command reproduction. Needs only Docker on the host.
#
#   bash scripts/reproduce.sh              tables and figures from the per-trace
#                                          data committed in results/raw (minutes)
#   bash scripts/reproduce.sh --validate   also rebuild ChampSim with the miss-dump
#                                          hook and re-run the synthetic validation
#   bash scripts/reproduce.sh --trace SPEC17/620.omnetpp_s-874B.champsimtrace.xz
#                                          also simulate and classify one DPC-4 trace
#   bash scripts/reproduce.sh --all        also simulate and classify every trace of
#                                          configs/traces_final.csv (many hours and
#                                          about 100 GB of downloads, one at a time)
#
# Everything lives in the Docker image p04-champsim:1 and the volume p04-sim;
# docs/CLEANUP.md says how to remove both.
set -euo pipefail
cd "$(dirname "$0")/.."
MODE=${1:-figures}
ARG=${2:-}
export MSYS_NO_PATHCONV=1

docker build -q -t p04-champsim:1 -f docker/Dockerfile docker
docker volume create p04-sim > /dev/null
run() { docker run --rm -v p04-sim:/sim -v "$PWD:/work" -w /work p04-champsim:1 bash -c "$1"; }

build_hooked() {
    run 'set -e
         bash scripts/01_fetch_champsim.sh > /dev/null
         cd /sim/ChampSim
         git checkout -q -- src/cache.cc
         python3 /work/scripts/apply_missdump.py .
         ./config.sh /work/configs/champsim/1C.fullBW.missdump.json
         make -j"$(nproc)" > /dev/null
         ls -l bin/1C.fullBW.missdump'
}

simulate() {   # $1 = trace path in the DPC-4 set
    run "set -e
         mkdir -p /sim/dumps results/raw/local
         STEM=\$(echo '$1' | sed -E 's/\.(champsimtrace|champsim|trace)\.(xz|gz)\$//' | tr '/' '_')
         P04_DUMP=/sim/dumps/\$STEM.bin.gz TRACE='$1' BIN=/sim/ChampSim/bin/1C.fullBW.missdump \
           OUT=results/raw/local TRACE_DIR=/sim/traces bash scripts/04_run_trace.sh
         cd analysis
         python3 classify.py ../results/raw/local/\$STEM.csv /sim/dumps/\$STEM.bin.gz
         rm -f /sim/dumps/\$STEM.bin.gz"
}

case "$MODE" in
  --validate)
    build_hooked
    run 'set -e
         mkdir -p /sim/synth /sim/dumps/synth
         python3 analysis/synth_traces.py /sim/synth
         for t in /sim/synth/*.xz; do
           n=$(basename "$t" .champsimtrace.xz)
           P04_DUMP=/sim/dumps/synth/$n.bin.gz /sim/ChampSim/bin/1C.fullBW.missdump \
             --warmup-instructions 500000 --simulation-instructions 3000000 "$t" > /dev/null
         done
         cd analysis
         python3 classify.py ../results/synthetic_validation.csv /sim/dumps/synth/*.bin.gz' ;;
  --trace) build_hooked; simulate "$ARG" ;;
  --all)
    build_hooked
    tail -n +2 configs/traces_final.csv | cut -d, -f5 | while read -r t; do simulate "$t"; done ;;
  figures) ;;
  *) echo "unknown option $MODE"; exit 1 ;;
esac

EXTRA=""
[ -d results/raw/local ] && EXTRA="results/raw/local"
run "python3 analysis/summarize.py results/study results/raw/dump_run2 results/raw/dump_run3 $EXTRA"
echo "tables and figures are in results/study/"
