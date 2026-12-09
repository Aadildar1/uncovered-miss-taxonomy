# Progress log

A dated record of what was done, the evidence it produced, and the concept
behind it. Raw outputs are in `logs/`; images for the report are in `evidence/`.

## 2026-12-09

| # | What was done | Evidence | Concept |
|---|---|---|---|
| 1 | Checked the laptop: Ryzen 5 5500U (6 cores / 12 threads), 7.3 GB RAM, about 51 GB free disk, Docker 29.10.1 | this table | ChampSim needs Linux; a container gives Linux without installing anything on Windows |
| 2 | Located and read the six P04 papers | `docs/paper-notes.md` | The literature defines the miss classes and shows the gap (no rule-based taxonomy on DPC-4 traces) |
| 3 | Created this repository and its folder layout | git history | One repository holds code, configs, logs and results so the work can be re-run |
| 4 | Built the Docker image `p04-champsim:1` (Ubuntu 24.04, g++, make, cmake, git, python3) | `docker/Dockerfile` | A Dockerfile is a recipe: anyone can rebuild the same environment |
| 5 | Cloned ChampSim (CMU-SAFARI fork used by DPC-4) at commit `6513c5c4` and built its dependencies | `logs/build_01_fetch_and_deps.log`, `evidence/01_champsim_commit_pinned.png` | Pinning one commit means every result can be traced to exact simulator code |
| 6 | Configured and compiled the DPC-4 single-core full-bandwidth baseline: Berti at L1D, Pythia at L2, no LLC prefetcher, DRRIP replacement, 4800 MTPS | `logs/build_02_compile_baseline.log`, `evidence/02_baseline_config_and_build.png` | The JSON file describes the simulated machine; `config.sh` turns it into build rules and `make` compiles one binary per configuration |
| 7 | Saved the DPC-4 trace manifest and measured trace sizes per suite | `configs/dpc4_manifest.txt` | Trace sizes decide how many traces fit on disk, so the subset must be planned before downloading |
| 8 | Smoke test: ran `654.roms_s-1021B` for 5M warm-up + 20M simulated instructions. IPC 2.32, 1208 LLC misses, 137 s wall time. Not a result: the window is short and this trace has very few LLC misses | `logs/smoke_01_roms_20M.log`, `evidence/03_first_trace_run.png` | Warm-up fills caches and trains predictors without counting statistics; the simulation phase is what gets measured |
| 9 | Wrote down where every downloaded item lives and how to remove it | `docs/CLEANUP.md` | Simulator and traces sit in one Docker volume, outside OneDrive and outside git |
| 10 | Published the repository on GitHub and added a workflow that builds ChampSim once and runs one job per trace | `.github/workflows/simulate.yml` | GitHub Actions runs the long simulations on GitHub's machines, so traces never touch the laptop |
| 11 | Pilot run 1 on GitHub (50M warm-up + 200M simulated): `654.roms_s` IPC 2.338, 6,678 LLC load misses; Ligra `PageRankDelta` IPC 1.05, 164,984 LLC load misses. Pipeline test, not a study result | `results/raw/pilot_run1/` | The short laptop run (IPC 2.32) and the long GitHub run (IPC 2.338) agree for the same trace, so both environments give the same simulator behaviour |
| 12 | Read the DPC-4 infrastructure page and the ChampSim module guide | `docs/trace-selection.md`, `docs/paper-notes.md` | Baseline Berti is the DPC-3 version; a prefetcher module's `prefetcher_cache_operate` hook sees every access to its cache (address, instruction pointer, hit or miss, access type), so the miss dump can be written as a module at the LLC |
| 13 | Wrote a seeded trace-selection script and drafted the rule: 32 traces, 8 per suite, 5 training + 3 held-out each. Draft only, not yet agreed | `scripts/select_traces.py`, `configs/traces_study.csv`, `docs/trace-selection.md` | Fixing the list by rule before any result exists prevents choosing traces that favour an outcome |
| 14 | Trace list accepted and frozen at tag `trace-list-v1` (32 traces: 20 training, 12 held-out) | git tag `trace-list-v1`, `configs/traces_study.csv` | A tag marks one exact commit, so anyone can check that the list existed before the results did |
| 15 | Wrote the miss-dump instrumentation: four small edits to ChampSim's `cache.cc` plus one header. It records misses and demand hits on prefetched lines at L1D, L2 and LLC | `instrumentation/`, `scripts/apply_missdump.py` | Instrumentation must observe without disturbing: with the dump on, `654.roms_s` gave the same cycle count (8,620,404) and the same miss counts as the unmodified baseline |
| 16 | Generated eight synthetic traces, each with one known access pattern | `analysis/synth_traces.py` | A classifier can only be trusted if it is first tested where the right answer is known |
| 17 | Wrote the rule-based classifier and ran it on the synthetic traces. Base-class purity: stream 100%, stride 100%, delta-set 100%, page-cross 100%, pointer chase 99%, cold 98%, reuse 89%, indirect about 75% | `analysis/classify.py`, `results/synthetic_validation.csv` | Purity = share of a known pattern's events given the right label. Indirect is the weakest: without data values it is separated from pointer chasing only by timing |
| 18 | Tested the dump workflow on GitHub with the two smoke traces (full 50M + 200M window). The instrumented simulator gave the same cycle counts as the baseline pilot (85,533,726 and 190,394,651), and the dump's LLC demand-miss count equals ChampSim's LOAD + RFO misses exactly | branch `sim-results`, folder `dumpruns/1` | Same cycles with and without the dump proves the instrumentation does not perturb the experiment |
| 19 | Started the dump run on the 32 study traces | `run-requests/missdump-002-study.txt` | Pushing a request file starts the workflow, so each run and its inputs are recorded in git |
