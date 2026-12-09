# Trace selection rule

Status: **fixed on 2026-12-09**, before any study run. The list is frozen at git
tag `trace-list-v1`. It may change only through the replacement rule in step 7,
and every replacement must be recorded in the progress log.

## Why a rule is needed

The assignment requires the trace list to be fixed before looking at results,
and training traces to be kept apart from held-out traces. A written rule that
a script applies is the simplest way to show that no trace was picked because
it gave a convenient answer.

## The rule

1. **Source.** Only `configs/dpc4_manifest.txt` (file names and sizes) is used.
   No simulation output is consulted.
2. **Suites.** SPEC17, ai-ml, gtrace_v2 (Google) and Graph. Graph has three
   sub-suites (GAP, GMS, Ligra).
3. **Count.** 8 traces per suite, 32 in total. Graph takes 3 GAP + 3 GMS +
   2 Ligra. The assignment asks for 5 to 8 per suite.
4. **One application, one trace.** Traces are grouped by application (for
   example all `605.mcf_s` slices form one group; all `arizona` traces form
   one group). Groups are shuffled and visited in turn, so a suite's 8 traces
   come from 8 different applications.
5. **Randomness.** A fixed seed, derived from the text
   `S5CSPE04-ABL2-P04-uncovered-miss-taxonomy`, drives every shuffle. Running
   `python scripts/select_traces.py` again gives the identical list.
6. **Training and held-out.** In pick order, the first 5 traces of each suite
   are training traces and the last 3 are held-out (20 + 12). Classifier rules
   and thresholds may be tuned on training traces only. Held-out traces are
   classified once, at the end, with the rules frozen.
7. **Reserves and replacement.** Four more traces per suite are listed as
   reserves. A study trace is replaced by the next reserve of the same suite
   and role only if (a) it cannot be downloaded or simulated, or (b) its
   baseline LLC demand-load MPKI is below 0.1, meaning it has too few misses to
   classify. Condition (b) uses only the baseline miss count, never the class
   shares. Every replacement is recorded in the progress log.

### Clarifications to step 7 (written 2026-12-10, before any reserve result existed)

The baseline run showed that six study traces fall under condition (b), five of
them in SPEC17, which has only four reserves. Step 7 did not say what happens
then, so three points are fixed here, before the reserve traces were simulated:

- Reserves have no role of their own. A reserve takes the role (train or
  held-out) of the trace it replaces. Failing traces are handled in pick order.
- A reserve whose own baseline MPKI is below 0.1 is skipped, for the same
  reason the original was.
- If a suite runs out of reserves, the failing trace is dropped and the suite
  keeps fewer than 8 traces. No trace outside the frozen list is added.

`analysis/apply_replacements.py` applies this mechanically and writes
`configs/traces_final.csv`.

## Run settings

| Setting | Value | Source |
|---|---|---|
| Configuration | `dpc4/1C.fullBW.baseline.json` | DPC-4 infrastructure page |
| Warm-up | 50 million instructions | our choice |
| Simulation | 200 million instructions | our choice |

The DPC-4 infrastructure page states that every trace has at least 250 million
instructions but does not state the warm-up and simulation split, so 50M + 200M
is our choice and must be reported as such.

## Known limits

- 8 traces per suite is a pilot. Confidence intervals will be wide and must be
  reported.
- Grouping by application is done from file names. It is a reasonable guess at
  what counts as one application, not ground truth.
- The MPKI threshold of 0.1 is a judgement. It is fixed here, before any study
  run, so it cannot be adjusted to suit the outcome.
