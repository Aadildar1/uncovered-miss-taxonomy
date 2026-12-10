# Where do prefetchers still fail? An uncovered-miss taxonomy for DPC-4 traces

Activity Based Learning 2, project P04. Advanced Computer Architecture and
Parallel Processing (S5CSPE04), Siddaganga Institute of Technology, 2026-27.

**Question.** With Berti at L1D and Pythia at L2 (the DPC-4 baseline), which
kinds of last-level-cache (LLC) misses remain, and how does that differ across
the SPEC17, AI-ML, Google and Graph trace suites?

**Answer (pilot, 29 traces).** The dominant class differs by suite.

| Suite | Traces | Largest classes (mean share of remaining misses, 95% bootstrap interval) |
|---|---|---|
| AI-ML | 8 | late prefetch 67% [57, 78], constant stride 13%, delta-set 8% |
| Graph | 8 | long reuse 59% [37, 79], cold 17%, late prefetch 7% |
| Google | 8 | instruction fetch (code) 29% [21, 37], cold 20%, long reuse 20% |
| SPEC17 | 5 | late prefetch 44% [17, 70], long reuse 32%, delta-set 10% |

![Class shares by suite](results/study/fig1_class_share_by_suite.png)

Full tables: `results/study/suite_summary.csv` (per suite, with intervals) and
`results/study/per_trace.csv`. Limits are listed at the end of this file.

## Reproduce

Needs only Docker. One command regenerates every table and figure from the
per-trace data committed in `results/raw/dump_run4/`:

```bash
bash scripts/reproduce.sh
```

Other modes of the same script:

```bash
bash scripts/reproduce.sh --validate     # rebuild ChampSim with the hook, re-run the synthetic validation
bash scripts/reproduce.sh --trace SPEC17/620.omnetpp_s-874B.champsimtrace.xz   # simulate and classify one trace
bash scripts/reproduce.sh --all          # every trace of the final list (many hours, about 100 GB of downloads)
```

The simulations themselves were run on GitHub Actions: pushing a file under
`run-requests/` starts `.github/workflows/missdump.yml`, which builds ChampSim
with the hook, runs one job per trace and commits the outputs to the
`sim-results` branch. `docs/CLEANUP.md` says how to remove the Docker image and
volume afterwards.

## Fixed inputs

| Item | Value |
|---|---|
| Simulator | ChampSim, CMU-SAFARI fork used by DPC-4 |
| Commit | `6513c5c45212ca677a9f046a51f278a70b0360f0` |
| Configuration | `dpc4/1C.fullBW.baseline.json` (Berti L1D, Pythia L2, no LLC prefetcher, 4800 MT/s), unmodified |
| Window | 50M warm-up + 200M measured instructions (our choice) |
| Traces | DPC-4 set, `configs/dpc4_manifest.txt` |
| Trace list | chosen by `scripts/select_traces.py` (fixed seed), frozen at tag `trace-list-v1` before any study run |
| Replacement rule | `docs/trace-selection.md` step 7, applied by `analysis/apply_replacements.py`; outcome in `configs/traces_final.csv` |

## Method in brief

1. **Miss dump.** `scripts/apply_missdump.py` adds ten lines to ChampSim's
   `cache.cc` and one header (`instrumentation/`). It records every miss, and
   every demand hit on a prefetched line, at L1D, L2 and the LLC. It only
   observes: all 32 study traces gave the same cycle count with and without it.
2. **Classifier.** `analysis/classify.py` gives each remaining LLC miss one of
   ten classes from instruction pointer, address and timing: late prefetch,
   page-cross, stream, constant stride, delta-set, long reuse, indirect,
   pointer chase, cold, and code (instruction fetch). Thresholds are named
   constants at the top of the file.
3. **Validation.** `analysis/synth_traces.py` generates eight traces with one
   known pattern each. Results: `results/synthetic_validation.csv`.
4. **Statistics.** `analysis/summarize.py`: mean share per suite over traces,
   95% bootstrap interval (10,000 resamples, fixed seed), and class MPKI.

## Layout

| Path | Contents |
|---|---|
| `analysis/` | Classifier, synthetic trace generator, replacement rule, tables and figures |
| `instrumentation/` | Miss-dump header and the patch it produces |
| `scripts/` | Build, run, trace selection, reproduction, evidence renderer |
| `configs/` | Trace manifest, frozen list, final list, simulator configuration |
| `.github/workflows/` | Workflows that run the simulations on GitHub |
| `run-requests/` | One file per requested run (pushing one starts a run) |
| `results/raw/` | ChampSim outputs and per-trace class counts of every run |
| `results/study/` | Final tables and figures |
| `docs/` | Paper notes, literature table and gap, trace-selection rule, progress log, clean-up guide |
| `report/` | Scripts that build the report and slides from the result tables |
| `logs/`, `evidence/` | Raw logs and images rendered from them |

## Runs

| Run | Folder | What |
|---|---|---|
| Baseline | `results/raw/baseline_run4/` | Unmodified baseline on the 32 frozen traces |
| Dump run 2 | `results/raw/dump_run2/` | Hooked simulator on the same 32 traces; cycle counts identical to the baseline |
| Dump run 3 | `results/raw/dump_run3/` | Reserve traces called for by the replacement rule |
| Dump run 4 | `results/raw/dump_run4/` | Final run with the completed classifier; the source of all reported numbers. Counts identical to runs 2 and 3 |

## Limits

- Pilot: 29 traces, 200M instructions each. Intervals are wide; SPEC17 has 5
  usable traces because most SPEC17 traces have almost no LLC misses left.
- Addresses only. Indirect and pointer chase are separated by timing alone
  (71% and 99% purity on synthetic traces). Long reuse is tested first, so an
  indirect access to a line seen before counts as long reuse.
- The delta-set rule is broad (any step with a 5% share of an instruction's steps).
- The code class was added after the first dump run showed LLC misses with no
  data access in Google traces. No other rule or threshold changed.
- Results hold for this commit, the DPC-3 version of Berti used by the DPC-4
  baseline, one core, full bandwidth and this window. Coverage of the baseline
  is not reported because no no-prefetcher run was made.

## Licence

MIT, see `LICENSE`. ChampSim and the DPC-4 traces belong to their authors.
