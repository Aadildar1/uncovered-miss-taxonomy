# Reading notes for P04 (working notes, not the handwritten submission)

These are study notes on the six papers listed in the P04 project sheet. Each
entry says what the paper does, what we take from it, and what it leaves open.
Check every number against the paper before quoting it.

## 1. Ayers et al., "Classifying Memory Access Patterns for Prefetching", ASPLOS 2020

- **Idea.** Classify a miss by *how its address is computed*, not by how it looks.
  For each miss-causing load PC there is a recurrence `A_n = f(A_{n-1})`.
- **Pattern table (Table 1).** Constant (`A_n = A_{n-1}`), delta (`A_n = A_{n-1} + d`,
  streaming / array traversal), pointer chase (`A_n = Ld(A_{n-1})`), indirect delta
  and indirect index (`M[N[i]]`), constant-plus-offset reference (linked list with a
  data offset).
- **Method.** Offline dataflow analysis of the binary plus a DynamoRIO Memtrace
  trace and a miss profile. Walk backwards from the miss PC to its previous
  occurrence, build a dependency graph (a "prefetch kernel"), then compact it
  (store-load bypassing, arithmetic reduction, zero pruning). Kernels are binned
  by the operations they need: constant; add; add+multiply; load+add; and so on.
- **Timeliness.** Compares kernel latency with the time between successive
  executions of the miss PC. Pointer chases have no slack to run ahead.
- **Findings.** libquantum is almost all "add" (stride). canneal, xsbench, xhpcg
  have under 20% stride-prefetchable misses. Google workloads (web search,
  knowledge graph, ads) have over 30% non-indirect misses, but many have long
  reuse distances, and there are far more distinct patterns than a stride
  prefetcher can track.
- **What it needs that we do not have.** The binary, register dataflow and memory
  values. ChampSim traces give only PC and address.
- **Use for P04.** Source of our class names. Our rules must infer the same
  classes from PC and address alone, which is the limit we must state.

## 2. Sun et al., "Why Do Prefetchers Fail? Let Agents Answer", arXiv 2608.13027 (2026)

- **Idea.** LLM agents diagnose, PC by PC, why a deployed prefetcher misses, then
  generate specialised sub-prefetchers (a "Mixture of Prefetchers").
- **Loop.** Simulate and log every demand access; attribute residual misses to
  PCs and rank hot PCs; one agent per hot PC gets the log, source and a sliced
  trace and must return a diagnosis with a runnable reproducer; cluster the
  diagnoses; evolve one sub-prefetcher per family; validate on held-out traces.
- **Failure families named.** Late confirmed stride, aliased multi-stream, short
  fixed-delta fan-out, irregular temporal recurrence; also capacity-defeated,
  translation-dominated and unpredictable misses.
- **Setup.** ChampSim, single core, SPEC CPU2006 and SPEC CPU2017 only.
- **Reported.** 17 engines (3 base + 14 sub-prefetchers), about 110 KB, 61.1%
  geomean IPC over no prefetching on held-out traces, about 1.91 billion tokens.
- **Gap it leaves.** SPEC only: no AI-ML, Graph or Google traces, no DPC-4. The
  diagnosis is done by agents, not by published rules, and no rule-based
  taxonomy is released. This is the gap P04 addresses.

## 3. Navarro-Torres et al., "Berti: an Accurate Local-Delta Data Prefetcher", MICRO 2022

- **Idea.** An L1D prefetcher that learns, per instruction pointer (IP), the
  *deltas* that would have been timely.
- **Delta vs stride.** Stride = difference between consecutive accesses of one
  IP. Local delta = difference between the current access and *any* earlier
  access of the same IP. A timely delta is one whose earlier access happened at
  least one fetch latency before.
- **Mechanism.** Measure fetch latency per L1D fill (timestamps in MSHR and
  prefetch queue). History table (8 sets x 16 ways, per IP) records address and
  timestamp. Table of deltas (16 entries, 16 deltas each) counts how often each
  timely delta appears: coverage above 65% prefetches to L1D, 35-65% to L2.
- **Addresses.** Trained on virtual addresses, so it can prefetch across pages;
  the request is dropped if the translation misses in the STLB. Disabling
  cross-page requests lowers its speedup only slightly.
- **Cost and results.** 2.55 KB; about 87% accuracy; +8.5% over IP-stride on
  memory-intensive SPEC CPU2017 and GAP; gain on GAP is small (about 1.9%).
- **Weak spots it admits.** Many interleaved striding IPs (CactuBSSN) overflow
  its tables; chaotic IPs in graph workloads are simply not prefetched.
- **Caution.** The DPC-4 infrastructure page says the baseline uses the Berti
  version submitted to DPC-3, not the MICRO 2022 version. Table sizes and
  thresholds in the simulator may differ from this paper; check the source in
  `prefetcher/berti/` before quoting numbers.
- **Use for P04.** Explains which misses should already be gone (per-IP regular
  deltas) and which survive: irregular IPs, table-capacity cases, and cases
  where the STLB drops the request.

## 4. Bera et al., "Pythia", MICRO 2021

- **Idea.** Prefetching as reinforcement learning. State = program features
  (basic: PC+delta, and the last four deltas). Action = one of 16 prefetch
  offsets (0 = no prefetch). Learning = SARSA with tile-coded Q-values.
- **Rewards.** Accurate and timely, accurate but late, out-of-page ("loss of
  coverage"), inaccurate, and no-prefetch; the last two depend on whether
  memory bandwidth usage is high or low.
- **Late prefetch.** Defined simply: the demand arrived before the prefetch fill.
- **Pages.** Works at L2 and never prefetches outside the 4 KB page; such an
  action is penalised instead of issued.
- **Cost and results.** About 25.5 KB; about 71% coverage; +22.4% over no
  prefetching in single core; weaker than Bingo on pure streaming (libquantum).
- **Not covered.** It is a spatial/delta prefetcher; it does not claim indirect
  or pointer-chasing coverage. It was not evaluated together with Berti.
- **Use for P04.** Gives our definition of "late prefetch" and the reason
  "page-cross" is a separate class for the L2 prefetcher.

## 5. Bakhshalipour et al., "Bingo Spatial Data Prefetcher", HPCA 2019

- **Idea.** Spatial prefetching: programs touch the same *set of blocks* inside
  a region each time similar code runs.
- **Terms.** Region/page = a few KB of contiguous blocks. Footprint = bit vector
  of blocks touched while the region is live. Trigger access = first access to
  the region.
- **Mechanism.** One history table, looked up first with the long event
  (PC+Address) and then with the short event (PC+Offset). With several short
  matches, a block is prefetched if it appears in at least 20% of them.
- **Cost and results.** About 119 KB; over 63% coverage; +60% over no
  prefetching on server and SPEC mixes.
- **Metrics.** Coverage = share of baseline misses removed; uncovered = the
  rest; overprediction = wrong prefetches normalised to baseline misses.
- **Use for P04.** Basis of our "delta-set" class: a repeated set of offsets
  inside a region, where order does not matter. Also the standard definitions of
  coverage and uncovered misses that we report.

## 6. Kanev et al., "Profiling a warehouse-scale computer", ISCA 2015

- **What.** Three years of sampled profiles from about 20,000 Google machines.
- **Findings.** No dominant application; flat profiles; a "datacenter tax"
  (protobuf, RPC, hashing, compression, allocation, data movement) of 22-27% of
  cycles. Low IPC. Front-end bound 15-30% of slots with very high instruction
  cache miss rates. Back-end bound mostly from data-cache stalls (50-60% of
  cycles). DRAM bandwidth mostly idle, so latency matters more than bandwidth.
- **Use for P04.** Explains why the Google traces should look different from
  SPEC: many distinct PCs each causing few misses, and latency-bound dependent
  accesses. It does not classify data misses, which is what we add.

## How the papers shape the classifier

| Class | Defined from | Why it can survive Berti + Pythia |
|---|---|---|
| Stream | Ayers (delta, d = 1 line) | Late, or too many concurrent streams |
| Constant stride | Ayers (delta), Berti (stride) | Late, or table capacity |
| Delta-set | Bingo (footprint), Berti (local deltas) | Order varies; set too large for the tables |
| Indirect | Ayers (indirect index, pointer chase) | Address depends on a loaded value |
| Long-reuse | Ayers (constant, long reuse distance) | Line was evicted, not unpredictable |
| Cold | Bingo (compulsory misses) | First touch of a line |
| Late prefetch | Pythia, Berti (timeliness) | Predicted correctly, arrived too late |
| Page-cross | Pythia (out-of-page), Berti (STLB drop) | Prefetch stopped at the page edge |
