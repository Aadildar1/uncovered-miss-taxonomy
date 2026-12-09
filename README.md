# Where do prefetchers still fail? An uncovered-miss taxonomy for DPC-4 traces

Activity Based Learning 2, project P04. Advanced Computer Architecture and
Parallel Processing (S5CSPE04), Siddaganga Institute of Technology, 2026-27.

**Question.** With Berti at L1D and Pythia at L2 (the DPC-4 baseline), which
kinds of last-level-cache misses remain, and how does that differ across the
AI-ML, Graph, Google and SPEC17 trace suites?

**Status.** Work in progress. The simulator builds and runs; the trace list,
the miss dump and the classifier are not done yet. See `docs/progress-log.md`.

## Fixed inputs

| Item | Value |
|---|---|
| Simulator | ChampSim, CMU-SAFARI fork used by DPC-4 |
| Commit | `6513c5c45212ca677a9f046a51f278a70b0360f0` |
| Configuration | `dpc4/1C.fullBW.baseline.json` (Berti L1D, Pythia L2, no LLC prefetcher, 4800 MTPS) |
| Traces | DPC-4 set, listed in `configs/dpc4_manifest.txt` |

## Layout

| Path | Contents |
|---|---|
| `docker/` | Dockerfile for the build environment |
| `scripts/` | Numbered build and run scripts, evidence renderer |
| `configs/` | Trace manifest and trace lists |
| `.github/workflows/` | Workflow that builds ChampSim and runs one job per trace |
| `logs/` | Raw build and run logs |
| `evidence/` | Images rendered from the logs, for the report |
| `results/` | Simulation outputs and analysis results |
| `docs/` | Reading notes, progress log, clean-up guide |

## Reproduce on a laptop (needs only Docker)

```bash
docker build -t p04-champsim:1 -f docker/Dockerfile docker
docker volume create p04-sim
docker run --rm -v p04-sim:/sim -v "$PWD:/work" p04-champsim:1 bash /work/scripts/01_fetch_champsim.sh
docker run --rm -v p04-sim:/sim -v "$PWD:/work" p04-champsim:1 bash /work/scripts/02_build_baseline.sh
docker run --rm -v p04-sim:/sim -v "$PWD:/work" p04-champsim:1 bash /work/scripts/03_smoke_run.sh
```

## Reproduce on GitHub

Run the `simulate` workflow from the Actions tab. It builds ChampSim at the
commit above and runs every trace named in the chosen trace list. Outputs are
attached to the workflow run as artifacts.
