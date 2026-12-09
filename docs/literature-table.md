# One-page literature table and gap statement

Check every figure against the paper before quoting it in the viva.

| # | Paper | Venue, year | Problem | Key idea | Evaluated on | Main reported result | What it leaves open for P04 |
|---|---|---|---|---|---|---|---|
| 1 | Ayers, Litz, Kozyrakis, Ranganathan, "Classifying Memory Access Patterns for Prefetching" | ASPLOS 2020 | Which misses can a prefetcher ever cover? | Classify a miss by how its address is computed (dataflow "prefetch kernel"): constant, delta, pointer chase, indirect | SPEC, PARSEC, HPC kernels, Google services; needs binary and memory values | Under 20% of misses are stride-like in canneal, xsbench, xhpcg; many distinct patterns in Google code | Needs the binary. Does not ask what remains after a modern prefetcher pair |
| 2 | Sun et al., "Why Do Prefetchers Fail? Let Agents Answer" | arXiv 2608.13027, 2026 | Why do deployed prefetchers still miss? | LLM agents diagnose misses per PC and generate specialised sub-prefetchers | ChampSim, SPEC CPU2006 and 2017 only | 61.1% geomean IPC gain over no prefetching (held-out) | SPEC only; diagnosis by agents, no published rule-based taxonomy; no DPC-4 suites |
| 3 | Navarro-Torres et al., "Berti: an Accurate Local-Delta Data Prefetcher" | MICRO 2022 | Accurate, timely L1D prefetching | Learn, per instruction, the deltas that would have arrived in time | SPEC CPU2017, GAP, CloudSuite | +8.5% over IP-stride; about 87% accuracy; 2.55 KB | Small gain on graphs; irregular instructions are simply not prefetched |
| 4 | Bera et al., "Pythia: A Customizable Hardware Prefetching Framework Using Online Reinforcement Learning" | MICRO 2021 | One prefetcher that adapts to workload and bandwidth | Reinforcement learning over program features; rewards for timely, late, out-of-page | SPEC, PARSEC, Ligra, CloudSuite | +22.4% over no prefetching, single core | Stays inside a 4 KB page; no indirect or pointer-chase coverage; not studied together with Berti |
| 5 | Bakhshalipour et al., "Bingo Spatial Data Prefetcher" | HPCA 2019 | Spatial patterns with high accuracy | Footprint of a region, looked up by PC+address then PC+offset | SPEC, server workloads | Over 63% coverage; +60% over no prefetching; about 119 KB | Defines coverage and uncovered misses but does not break the uncovered part down |
| 6 | Kanev et al., "Profiling a Warehouse-Scale Computer" | ISCA 2015 | Where do datacentre cycles go? | Fleet-wide sampling of about 20,000 machines for three years | Google production fleet | Flat profiles; 22-27% "datacentre tax"; data-cache stalls dominate the back end | Shows Google code differs from SPEC, but does not classify data misses |

## Gap statement

Prefetcher papers report how many misses they remove. Few report what the
remaining misses are. Ayers et al. classify misses by address computation but
need the program binary and do not study a modern prefetcher pair. Sun et al.
diagnose prefetcher failures, but with language-model agents, on SPEC only, and
without publishing a rule set. **No published study gives a rule-based,
reproducible breakdown of the last-level-cache misses that remain under the
DPC-4 baseline (Berti at L1D, Pythia at L2) across all four DPC-4 suites
(SPEC17, AI-ML, Google, Graph).** This project builds that breakdown from
instruction pointer and address alone, validates the rules on synthetic traces
with known patterns, and reports per suite which class holds the largest share
of the remaining misses, with confidence intervals.
