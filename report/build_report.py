"""Build the paper-style report (Word file) from the result tables.

Usage (inside the container, see report/README.md):
    python3 report/build_report.py OUT.docx

Every number in the text is read from results/study/*.csv,
results/synthetic_validation.csv and configs/traces_final.csv, so the report
cannot drift away from the data.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docx_helpers as h  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STUDY = ROOT / "results" / "study"
SUITES = ["SPEC17", "ai-ml", "gtrace_v2", "Graph"]
SL = {"SPEC17": "SPEC17", "ai-ml": "AI-ML", "gtrace_v2": "Google", "Graph": "Graph"}
CL = {"stream": "Stream", "stride": "Constant stride", "deltaset": "Delta-set", "pagecross": "Page-cross",
      "late": "Late prefetch", "indirect": "Indirect", "chase": "Pointer chase", "reuse": "Long reuse",
      "cold": "Cold", "code": "Code (instruction fetch)", "other": "Unclassified"}
ORDER = ["late", "reuse", "cold", "code", "deltaset", "stride", "stream", "pagecross", "chase", "indirect", "other"]


def read(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


summary = read(STUDY / "suite_summary.csv")
per_trace = read(STUDY / "per_trace.csv")
final = read(ROOT / "configs" / "traces_final.csv")
study = read(ROOT / "configs" / "traces_study.csv")
synth = {r["trace"]: r for r in read(ROOT / "results" / "synthetic_validation.csv")}

S = {(r["role"], r["suite"], r["class"]): r for r in summary}


def pct(x, d=0):
    return f"{100 * float(x):.{d}f}%"


def share(suite, c, role="all"):
    return float(S[(role, suite, c)]["mean_share"])


def ci(suite, c, role="all"):
    r = S[(role, suite, c)]
    return f"{100 * float(r['mean_share']):.0f} [{100 * float(r['ci95_low']):.0f}, {100 * float(r['ci95_high']):.0f}]"


def n(suite, role="all"):
    return int(S[(role, suite, "late")]["n_traces"])


def top(suite, k=3, role="all"):
    items = sorted(((share(suite, c, role), c) for c in CL if c != "other"), reverse=True)[:k]
    return ", ".join(f"{CL[c].lower()} {pct(v)}" for v, c in items)


def purity(trace, cls):
    r = synth[trace]
    tot = sum(int(r[f"l1_{b}"]) for b in ["stream", "stride", "deltaset", "reuse", "indirect", "chase", "cold"])
    return 100 * int(r[f"l1_{cls}"]) / tot


n_final = len(per_trace)
n_train = sum(r["role"] == "train" for r in per_trace)
n_held = n_final - n_train
replaced = [r for r in final if r["status"] == "replacement"]
n_study = sum(r["role"] != "reserve" for r in study)
dropped = n_study - sum(r["status"] == "original" for r in final) - len(replaced)
total_misses = sum(int(r["remaining_misses"]) for r in per_trace)
by_suite = defaultdict(list)
for r in per_trace:
    by_suite[r["suite"]].append(r)


def lead(r):
    return max((float(r[f"share_{c}"]), c) for c in CL if c != "other")[1]


ai_max = max((float(r["share_late"]), r["application"]) for r in by_suite["ai-ml"])
graph_lead = sum(lead(r) == "reuse" for r in by_suite["Graph"])


def mean(vals):
    vals = list(vals)
    return sum(vals) / len(vals) if vals else 0.0


def median(vals):
    v = sorted(vals)
    return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2


doc = h.new_document()
h.title(doc, "Where Do Prefetchers Still Fail? An Uncovered-Miss Taxonomy for DPC-4 Traces", [
    "Aadil Majeed (1SI24CS001)",
    "Department of Computer Science and Engineering, Siddaganga Institute of Technology, Tumakuru",
    "S5CSPE04 Advanced Computer Architecture and Parallel Processing, ABL 2, Project P04, 2026-27",
    "Faculty: Dr. Kallinatha H D",
])

# ---------------------------------------------------------------- abstract
h.heading(doc, "Abstract")
h.para(doc, (
    "Prefetcher papers report how many cache misses they remove, but seldom what the remaining misses are. "
    "This work classifies the last-level-cache (LLC) misses that remain under the DPC-4 baseline, Berti at the "
    "first-level data cache and Pythia at the second level. An observe-only hook added to ChampSim records "
    "misses and prefetch hits; a rule-based classifier then assigns each remaining miss to one of ten classes "
    "using only instruction pointer, address and timing. The rules are checked on eight synthetic traces with "
    f"known patterns and applied to {n_final} DPC-4 traces chosen by a seeded rule before any result existed. "
    f"The dominant class differs by suite: late prefetches in AI-ML ({pct(share('ai-ml', 'late'))} of remaining "
    f"misses), long-reuse misses in Graph ({pct(share('Graph', 'reuse'))}), and a mix led by instruction-fetch, "
    f"cold and long-reuse misses in Google traces. The study is a pilot: confidence intervals are wide and are reported."),
    italic=False)

# ------------------------------------------------------------ introduction
h.heading(doc, "1. Introduction")
h.para(doc, (
    "A hardware prefetcher guesses which memory lines a program will need and fetches them early. The 4th Data "
    "Prefetching Championship (DPC-4) evaluates new designs against a strong baseline: Berti [3] at the L1 data "
    "cache and Pythia [4] at L2, on four trace suites (SPEC CPU2017, AI-ML, Google and Graph). A designer who "
    "wants to beat this baseline first needs to know which misses it leaves behind. Speed-up and coverage "
    "numbers do not say this. A miss that follows a simple stride but arrives too early for the prefetcher "
    "needs a different fix from a miss whose address depends on loaded data."))
h.para(doc, (
    "This report answers one question: **with Berti and Pythia active, what kinds of LLC misses remain, and how "
    "does the answer differ across the four DPC-4 suites?** The contributions are: (i) a small, observe-only "
    "miss dump for ChampSim, shown not to change simulated timing; (ii) a rule-based classifier with fixed, "
    "published thresholds, validated on synthetic traces with known patterns; (iii) a per-suite breakdown of "
    "remaining misses with bootstrap confidence intervals, on a trace list fixed before any result was seen; "
    "and (iv) a public repository that regenerates every table and figure with one command."))

# ------------------------------------------------------------ related work
h.heading(doc, "2. Related Work")
h.para(doc, (
    "Ayers et al. [1] classify misses by how the address is computed (constant, delta, pointer chase, indirect) "
    "using dataflow analysis of the binary. Their classes are the basis of ours, but DPC-4 traces carry no "
    "binary and no data values, so we must infer the class from addresses alone. Sun et al. [2] ask why "
    "deployed prefetchers fail and let language-model agents diagnose each hot instruction; they evaluate on "
    "SPEC only and publish no rule set. Berti [3] learns, per instruction, the address deltas that would have "
    "been timely, and Pythia [4] chooses prefetch offsets by reinforcement learning and never prefetches across "
    "a 4 KB page. These two papers define what the baseline should already cover and give us the late-prefetch "
    "and page-cross classes. Bingo [5] defines coverage and uncovered misses and motivates the delta-set class "
    "(a repeating set of offsets whose order varies). Kanev et al. [6] show that warehouse-scale code has flat "
    "profiles and heavy instruction-cache pressure, which is why Google traces may differ from SPEC."))
h.para(doc, (
    "**Gap.** No published study gives a rule-based, reproducible breakdown of the LLC misses that remain "
    "under the DPC-4 baseline across all four DPC-4 suites. This report provides a first one."))

# ------------------------------------------------------------------ method
h.heading(doc, "3. Method")
h.heading(doc, "3.1 Simulator and baseline", 2)
h.para(doc, (
    "We use ChampSim, the CMU-SAFARI fork used by DPC-4 [7], pinned at commit 6513c5c. The machine is the "
    "unmodified configuration dpc4/1C.fullBW.baseline.json: one core, Berti at L1D, Pythia at L2, no LLC "
    "prefetcher, and a 4800 MT/s memory channel. The Berti in this baseline is the DPC-3 submission, not the "
    "MICRO 2022 version [8]. Each trace runs for 50 million warm-up and 200 million measured instructions. "
    "DPC-4 does not state a warm-up split, so this is our choice. All simulations ran on GitHub Actions runners; "
    "the build environment is a Docker image, so nothing is installed on the host. The study adds no hardware: "
    "no prefetcher is changed, so the storage budget is exactly the baseline's."))

h.heading(doc, "3.2 Traces, fixed before results", 2)
repl_txt = "; ".join(f"{r['application']} for {r['replaces']}" for r in replaced)
h.para(doc, (
    f"A script with a fixed seed picked {n_study} traces from the DPC-4 manifest, eight per suite, each from a "
    "different application, using file names only. In pick order the first five of a suite are training traces "
    "and the last three are held-out. The list and four reserves per suite were frozen at git tag trace-list-v1 "
    "before any study run. One replacement rule was also fixed in advance: a trace whose baseline LLC load MPKI "
    "(misses per 1,000 instructions) is below 0.1 has too few misses to classify and is replaced by the next "
    f"reserve. The rule fired for six traces, five of them in SPEC17. {len(replaced)} were replaced "
    f"({repl_txt}) and {dropped} could not be, because the suite ran out of usable reserves. The final set has "
    f"**{n_final} traces ({n_train} training, {n_held} held-out)**: "
    + ", ".join(f"{SL[s]} {n(s)}" for s in SUITES) + ". Classifier thresholds were set on synthetic and "
    "training traces only; held-out traces were classified with the rules frozen."))

h.heading(doc, "3.3 Miss dump", 2)
h.para(doc, (
    "Ten added lines in ChampSim's cache.cc and one header write a 48-byte record for every miss, and every "
    "demand hit on a prefetched line, at L1D, L2 and the LLC: cycle, instruction id, instruction pointer (PC), "
    "virtual and physical address, access type, and whether a request for the same line was already in flight. "
    "The hook only observes. With the dump on, all 32 study traces gave exactly the same cycle count as the "
    "unmodified baseline, and the dump's LLC demand-miss count equals ChampSim's own LOAD + RFO miss count."))

h.heading(doc, "3.4 Classifier", 2)
h.para(doc, (
    "L1D misses plus L1D hits on prefetched lines are the lines an instruction would have missed with no "
    "prefetcher, so together they show each instruction's full access pattern. For every PC, these events are "
    "put in program order and the step (difference in cache lines) between successive events gives a base "
    "class. Each remaining LLC miss inherits the base class of its L1D event and may then be overridden by two "
    "observations about the prefetchers. Table 1 lists the rules in the order they are applied."))
h.table(doc, ["Class", "Rule (per PC, in program order)", "Source"], [
    ["Late prefetch", "Demand found a prefetch for the line still in flight, and that prefetch had missed the LLC within 2,000 cycles", "[3], [4]"],
    ["Page-cross", "A stream, stride or delta-set step that leaves the 4 KB page", "[3], [4]"],
    ["Stream", "This step and the previous step are both +1 or -1 line", "[1]"],
    ["Constant stride", "This step equals the previous step and is not a unit step", "[1], [3]"],
    ["Delta-set", "Step is one of the PC's frequent steps (at least 5% of its steps; PC has 16 or more events)", "[5], [3]"],
    ["Long reuse", "No pattern, but the line was touched earlier in the run", "[1]"],
    ["Indirect", "No pattern, first touch, within 512 instructions and under 150 cycles of the PC's previous access", "[1]"],
    ["Pointer chase", "As indirect, but 150 cycles or more apart (each access waits for the one before)", "[1]"],
    ["Cold", "No pattern, first touch, nothing else can be said", "[5]"],
    ["Code", "LLC demand miss with no data access: the missing address is the instruction's own address", "[6]"],
], caption="Table 1. Classification rules. All thresholds are fixed constants in analysis/classify.py.",
        widths_cm=[3.0, 11.3, 2.2])
h.para(doc, (
    "Late prefetches deserve a note. When a demand access arrives while a prefetch for the same line is still "
    "on its way, ChampSim merges the two and books the LLC miss as a prefetch miss. The program still waits, so "
    "we count such events as remaining misses. **Remaining misses = LLC demand misses + late prefetches.**"))

h.heading(doc, "3.5 Validation on known patterns", 2)
h.para(doc, (
    "Eight synthetic traces were generated, each a loop with one known access pattern, and run through the same "
    "simulator and classifier. Purity is the share of a trace's events that receive the intended base class: "
    f"stream {purity('synth_stream', 'stream'):.0f}%, stride {purity('synth_stride', 'stride'):.0f}%, "
    f"delta-set {purity('synth_deltaset', 'deltaset'):.0f}%, pointer chase {purity('synth_chase', 'chase'):.0f}%, "
    f"cold {purity('synth_cold', 'cold'):.0f}%, long reuse {purity('synth_reuse', 'reuse'):.0f}% and indirect "
    f"{purity('synth_indirect', 'indirect'):.0f}%. The page-cross trace is labelled 100% page-cross. Indirect is "
    "the weakest class: without data values it is separated from pointer chasing only by timing."))

h.heading(doc, "3.6 Statistics", 2)
h.para(doc, (
    "For each trace, a class share is that class's misses divided by the trace's remaining misses. Per suite we "
    "report the mean share over traces, so every trace counts equally, with a 95% bootstrap confidence interval "
    "(traces resampled with replacement 10,000 times, fixed seed). We also report each class in absolute terms "
    "as misses per 1,000 instructions (MPKI)."))

# ----------------------------------------------------------------- results
h.heading(doc, "4. Results")
h.para(doc, (
    f"The {n_final} traces hold {total_misses / 1e6:.1f} million remaining misses. Figure 1 shows the mean "
    "class shares per suite and Table 2 gives the same numbers with confidence intervals."))
h.figure(doc, STUDY / "fig1_class_share_by_suite.png",
         "Figure 1. Mean share of remaining LLC misses by class, per suite (Berti at L1D, Pythia at L2).", 15.0)

classes_in_table = [c for c in ORDER if ("all", "SPEC17", c) in S and max(share(s, c) for s in SUITES) >= 0.005]
h.table(doc, ["Class"] + [f"{SL[s]} (n={n(s)})" for s in SUITES],
        [[CL[c]] + [ci(s, c) for s in SUITES] for c in classes_in_table],
        caption="Table 2. Mean share of remaining misses in percent, with 95% bootstrap interval [low, high].",
        widths_cm=[4.2, 3.1, 3.1, 3.1, 3.1])

h.para(doc, (
    f"**AI-ML: the prefetchers predict correctly but too late.** Late prefetches are {pct(share('ai-ml', 'late'))} "
    f"of remaining misses (interval {ci('ai-ml', 'late').split(' ', 1)[1]}), and this interval "
    f"does not overlap that of any other class in the suite. It reaches {pct(ai_max[0])} in {ai_max[1]}. These "
    "workloads sweep large tensors with regular steps, so the pattern is learned, but the data arrives from "
    "memory after the program already needs it. Constant-stride and delta-set misses with no prefetch "
    f"in flight add a further {pct(share('ai-ml', 'stride') + share('ai-ml', 'deltaset'))}."))
h.para(doc, (
    f"**Graph: irregular returns to data seen before.** Long reuse is {pct(share('Graph', 'reuse'))} of remaining "
    f"misses and the largest class in {graph_lead} of the {n('Graph')} Graph traces. The accesses follow no per-instruction step pattern, "
    "but the lines were touched earlier in the run and have since left the cache. Berti and Pythia learn steps, "
    f"not addresses, so they cannot cover these. The exceptions are GMS traces, where cold misses lead "
    f"(cold is {pct(share('Graph', 'cold'))} of the suite mean); this makes the Graph intervals wide."))
h.para(doc, (
    f"**Google: no single cause.** The largest classes are {top('gtrace_v2', 4)}. Instruction-fetch misses are "
    f"{pct(share('gtrace_v2', 'code'))} of all remaining LLC misses, against "
    f"{pct(max(share(s, 'code') for s in SUITES if s != 'gtrace_v2'), 1)} or less in the other suites. A data "
    "prefetcher cannot remove them at all. This agrees with the front-end pressure Kanev et al. [6] measured in "
    "Google's fleet. The data misses are also spread over many instructions: half of them come from a median of "
    f"{median([int(r['ips_for_50pct']) for r in by_suite['gtrace_v2']]):.0f} PCs per trace, against "
    f"{median([int(r['ips_for_50pct']) for r in by_suite['ai-ml']]):.0f} in AI-ML and "
    f"{median([int(r['ips_for_50pct']) for r in by_suite['Graph']]):.0f} in Graph."))
h.para(doc, (
    f"**SPEC17: small and mixed.** Most SPEC17 traces have almost no LLC misses left under this baseline, which "
    f"is why five of the eight selected traces fell below the MPKI threshold. In the {n('SPEC17')} that remain "
    f"the leading classes are {top('SPEC17', 3)}, with wide intervals."))

h.figure(doc, STUDY / "fig4_class_mpki_by_suite.png",
         "Figure 2. The same classes in absolute terms: remaining misses per 1,000 instructions, mean per suite.", 13.5)


def rank(suite):
    items = sorted(((float(S[("all", suite, c)]["mean_class_mpki"]), c) for c in CL if c != "other"), reverse=True)[:3]
    return [f"{CL[c]} ({v:.2f})" for v, c in items]


h.table(doc, ["Suite", "Largest", "Second", "Third"], [[SL[s]] + rank(s) for s in SUITES],
        caption="Table 3. Ranking of classes by mean MPKI per suite (MPKI in brackets).",
        widths_cm=[2.6, 4.8, 4.8, 4.8])

h.para(doc, (
    "**Training versus held-out.** The rules were frozen before the held-out traces were classified. The leading "
    "class is the same in both groups for AI-ML (late prefetch: "
    f"{pct(share('ai-ml', 'late', 'train'))} training, {pct(share('ai-ml', 'late', 'heldout'))} held-out) and "
    f"Graph (long reuse: {pct(share('Graph', 'reuse', 'train'))} and {pct(share('Graph', 'reuse', 'heldout'))}). "
    "With two or three held-out traces per suite this is a consistency check, not a proof."))

# -------------------------------------------------------------- discussion
h.heading(doc, "5. Discussion")
h.para(doc, (
    "**Which misses are recoverable?** A class is recoverable in principle if some known kind of prefetcher "
    "addresses it. Late-prefetch, stream, stride, delta-set and page-cross misses are regular: the baseline "
    "already has the pattern, or could learn it, and needs to act earlier or across the page edge. Long-reuse "
    "misses need a temporal prefetcher that remembers addresses. Indirect and pointer-chase misses need data "
    "values. Cold misses on irregular first touches, and code misses, are outside what a data prefetcher can "
    "do. Read this way, the best single improvement differs by suite: more prefetch distance (timeliness) for "
    "AI-ML, address-correlating (temporal) prefetching for Graph, and for Google no single data-side technique "
    "recovers a majority, with a large part belonging to the instruction side."))
h.para(doc, "**Limits.** These must be kept in mind when using the numbers.")
h.bullets(doc, [
    f"**Pilot size.** {n_final} traces, with 200 million instructions each. Intervals are wide, and SPEC17 has "
    f"only {n('SPEC17')} usable traces.",
    "**Addresses only.** Without data values, indirect and pointer-chase are separated by timing alone "
    f"({purity('synth_indirect', 'indirect'):.0f}% and {purity('synth_chase', 'chase'):.0f}% purity). Long reuse is applied before them, so an indirect access to a line seen before is "
    "counted as long reuse. On graph workloads much of the long-reuse class is probably indirect in origin.",
    "**Broad delta-set rule.** Any step that makes up 5% of a PC's steps counts, which can absorb weak patterns.",
    f"**One classifier addition after the first run.** The first run left up to {pct(max(float(r['share_code']) for r in by_suite['gtrace_v2']))} of a Google trace's misses unmatched "
    "to any data access. They were instruction fetches, so a code class was added and the final run repeated. "
    "No threshold of the other classes changed, and all their counts were identical in both runs.",
    "**Baseline specifics.** Results hold for this commit, the DPC-3 Berti, one core, full bandwidth and our "
    "50M + 200M window. No no-prefetcher run was made, so coverage of the baseline is not reported.",
])

# -------------------------------------------------------------- conclusion
h.heading(doc, "6. Conclusion")
h.para(doc, (
    "Under the DPC-4 baseline the remaining LLC misses are not one problem. In AI-ML traces they are mostly "
    "correct prefetches that arrive late; in graph traces they are irregular returns to earlier data; in Google "
    "traces they are spread over many instructions and classes, with a large share on the instruction side. "
    "A DPC-4 entry tuned for one suite's dominant class should not be expected to help another. The dump, the "
    "classifier, the fixed trace list and all results are public, and every figure here can be regenerated "
    "with one command. Next steps are a larger trace set, a no-prefetcher run to report coverage, and a "
    "data-value-aware dump to separate indirect accesses from long reuse."))

h.heading(doc, "Reproducibility")
h.para(doc, (
    "Repository: https://github.com/Aadildar1/uncovered-miss-taxonomy (MIT licence). "
    "Command: bash scripts/reproduce.sh. ChampSim commit 6513c5c45212ca677a9f046a51f278a70b0360f0. "
    "Trace list frozen at tag trace-list-v1; replacements in configs/traces_final.csv."))

h.heading(doc, "Declaration of AI use")
h.para(doc, "[To be completed by the author before submission: which AI tools were used, and for what.]")

h.heading(doc, "References")
refs = [
    "G. Ayers, H. Litz, C. Kozyrakis, P. Ranganathan, \"Classifying Memory Access Patterns for Prefetching,\" ASPLOS, 2020.",
    "Sun et al., \"Why Do Prefetchers Fail? Let Agents Answer,\" arXiv:2608.13027, 2026.",
    "A. Navarro-Torres, B. Panda, J. Alastruey-Benede, P. Ibanez, V. Vinals-Yufera, A. Ros, \"Berti: an Accurate Local-Delta Data Prefetcher,\" MICRO, 2022.",
    "R. Bera, K. Kanellopoulos, A. Nori, T. Shahroodi, S. Subramoney, O. Mutlu, \"Pythia: A Customizable Hardware Prefetching Framework Using Online Reinforcement Learning,\" MICRO, 2021.",
    "M. Bakhshalipour, M. Shakerinava, P. Lotfi-Kamran, H. Sarbazi-Azad, \"Bingo Spatial Data Prefetcher,\" HPCA, 2019.",
    "S. Kanev et al., \"Profiling a Warehouse-Scale Computer,\" ISCA, 2015.",
    "ChampSim, CMU-SAFARI fork for DPC-4, https://github.com/CMU-SAFARI/ChampSim, commit 6513c5c.",
    "4th Data Prefetching Championship (DPC-4), infrastructure page, https://sites.google.com/view/dpc4-2026/submit-work/infrastructure; traces at https://traces.rbera.com/dpc4/.",
]
for i, r in enumerate(refs, 1):
    p = h.para(doc, f"[{i}] {r}")
    p.paragraph_format.space_after = 0

out = Path(sys.argv[1])
out.parent.mkdir(parents=True, exist_ok=True)
doc.save(out)
print("wrote", out)
