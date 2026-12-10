"""Build the 10-slide presentation from the result tables.

Usage:  python report/build_slides.py OUT.pptx      (needs python-pptx)
Numbers are read from results/study/*.csv and results/synthetic_validation.csv.
"""
import csv
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
STUDY = ROOT / "results" / "study"
SUITES = ["SPEC17", "ai-ml", "gtrace_v2", "Graph"]
SL = {"SPEC17": "SPEC17", "ai-ml": "AI-ML", "gtrace_v2": "Google", "Graph": "Graph"}
CL = {"stream": "stream", "stride": "constant stride", "deltaset": "delta-set", "pagecross": "page-cross",
      "late": "late prefetch", "indirect": "indirect", "chase": "pointer chase", "reuse": "long reuse",
      "cold": "cold", "code": "code (instruction fetch)"}
NAVY, ACCENT, GREY, LIGHT = RGBColor(0x14, 0x21, 0x3D), RGBColor(0xE6, 0x9F, 0x00), RGBColor(0x55, 0x5B, 0x66), RGBColor(0xF3, 0xF4, 0xF6)
FONT = "Calibri"


def read(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


S = {(r["role"], r["suite"], r["class"]): r for r in read(STUDY / "suite_summary.csv")}
per_trace = read(STUDY / "per_trace.csv")
synth = {r["trace"]: r for r in read(ROOT / "results" / "synthetic_validation.csv")}
N = len(per_trace)


def share(suite, c, role="all"):
    return 100 * float(S[(role, suite, c)]["mean_share"])


def top(suite, k=3):
    items = sorted(((share(suite, c), c) for c in CL), reverse=True)[:k]
    return ", ".join(f"{CL[c]} {v:.0f}%" for v, c in items)


def n(suite):
    return int(S[("all", suite, "late")]["n_traces"])


def purity(trace, cls):
    r = synth[trace]
    tot = sum(int(r[f"l1_{b}"]) for b in ["stream", "stride", "deltaset", "reuse", "indirect", "chase", "cold"])
    return 100 * int(r[f"l1_{cls}"]) / tot


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
count = [0]


def text(slide, x, y, w, h, lines, size=20, color=NAVY, bold=False, gap=8):
    """lines: list of str or (str, dict) where dict may set size/bold/color/bullet."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, ln in enumerate(lines):
        opts = {}
        if isinstance(ln, tuple):
            ln, opts = ln
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(opts.get("gap", gap))
        r = p.add_run()
        r.text = ("•  " if opts.get("bullet") else "") + ln
        r.font.name = FONT
        r.font.size = Pt(opts.get("size", size))
        r.font.bold = opts.get("bold", bold)
        r.font.color.rgb = opts.get("color", color)
    return tb


def slide(title, notes):
    s = prs.slides.add_slide(BLANK)
    count[0] += 1
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(1.05), prs.slide_width, Inches(0.06))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT
    line.line.fill.background()
    text(s, 0.5, 0.2, 12.3, 0.8, [title], size=30, color=RGBColor(255, 255, 255), bold=True)
    text(s, 0.5, 7.0, 10, 0.4, ["P04  |  Uncovered-miss taxonomy for DPC-4 traces  |  Aadil Majeed, 1SI24CS001"], size=11, color=GREY)
    text(s, 12.3, 7.0, 0.8, 0.4, [str(count[0])], size=11, color=GREY)
    s.notes_slide.notes_text_frame.text = notes
    return s


def card(s, x, y, w, h, head, body, size=16):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT
    box.line.fill.background()
    box.adjustments[0] = 0.06
    text(s, x + 0.2, y + 0.12, w - 0.4, 0.5, [head], size=size + 2, bold=True, color=NAVY)
    text(s, x + 0.2, y + 0.62, w - 0.4, h - 0.7, body, size=size, color=GREY, gap=5)


B = {"bullet": True}

# 1 ---------------------------------------------------------------- title
s = prs.slides.add_slide(BLANK)
count[0] += 1
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid()
bg.fill.fore_color.rgb = NAVY
bg.line.fill.background()
acc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(3.55), Inches(2.2), Inches(0.08))
acc.fill.solid()
acc.fill.fore_color.rgb = ACCENT
acc.line.fill.background()
W = RGBColor(255, 255, 255)
text(s, 0.8, 1.5, 11.5, 2.0, ["Where Do Prefetchers Still Fail?", ("An uncovered-miss taxonomy for DPC-4 traces", {"size": 26, "bold": False})], size=44, color=W, bold=True)
text(s, 0.8, 3.9, 11.5, 2.5, [
    "Aadil Majeed  |  1SI24CS001  |  V semester, CSE",
    "S5CSPE04 Advanced Computer Architecture and Parallel Processing  |  ABL 2, Project P04",
    "Siddaganga Institute of Technology, Tumakuru  |  Faculty: Dr. Kallinatha H D",
], size=18, color=RGBColor(0xD0, 0xD5, 0xDD))
s.notes_slide.notes_text_frame.text = (
    "Good morning. My project asks a simple question: after the best current prefetchers have done their work, "
    "which cache misses are still left, and why? (20 seconds)")

# 2 -------------------------------------------------------------- problem
s = slide("The problem: coverage numbers do not say what is left",
          "A prefetcher guesses which memory a program needs next. Papers report speed-up and coverage. But a designer "
          "who wants to beat the baseline needs to know the kind of miss that remains, because each kind needs a "
          "different fix. DPC-4's baseline is Berti at L1D plus Pythia at L2. (40 seconds)")
text(s, 0.6, 1.5, 7.2, 4.8, [
    ("A prefetcher fetches memory lines before the program asks for them.", B),
    ("DPC-4 baseline: Berti at L1D + Pythia at L2. Strong, but not perfect.", B),
    ("Papers report how many misses are removed. Few report what the remaining misses are.", B),
    ("Each kind of remaining miss needs a different fix: a late stride miss is not an indirect miss.", B),
], size=22, gap=16)
card(s, 8.2, 1.6, 4.5, 4.4, "Research question", [
    "With Berti and Pythia active, what kinds of last-level-cache misses remain?",
    "How does the answer differ across SPEC17, AI-ML, Google and Graph traces?"], size=19)

# 3 --------------------------------------------------------- literature
s = slide("What the literature gives us, and the gap",
          "Six papers. Ayers gives the class names but needs the program binary. Sun and co-authors diagnose failures "
          "with AI agents, on SPEC only. Berti and Pythia tell us what the baseline should already cover. Bingo "
          "defines uncovered misses. Kanev shows Google code is different. Nobody has published a rule-based "
          "breakdown for the DPC-4 baseline on all four suites. (45 seconds)")
rows = [("Ayers et al., ASPLOS 2020", "Classes by address computation; needs the binary"),
        ("Sun et al., arXiv 2026", "Agents diagnose failures; SPEC only, no rule set"),
        ("Berti, MICRO 2022", "Timely per-instruction deltas at L1D"),
        ("Pythia, MICRO 2021", "Reinforcement learning at L2; stays inside a 4 KB page"),
        ("Bingo, HPCA 2019", "Defines coverage and uncovered misses"),
        ("Kanev et al., ISCA 2015", "Google code: flat profiles, front-end pressure")]
y = 1.45
for a, b in rows:
    text(s, 0.6, y, 3.6, 0.5, [a], size=17, bold=True)
    text(s, 4.2, y, 4.6, 0.5, [b], size=17, color=GREY)
    y += 0.78
card(s, 9.1, 1.6, 3.7, 4.5, "Gap", [
    "No rule-based, reproducible breakdown of the misses that remain under Berti + Pythia across all four DPC-4 suites."], size=19)

# 4 ----------------------------------------------------------------- setup
s = slide("Method 1: a fixed, checkable experiment",
          "Everything that could bias the result was fixed first. The simulator commit is pinned. The trace list was "
          "chosen by a seeded script from file names only, and frozen with a git tag before any result. A rule written "
          "in advance replaced traces with too few misses. Simulations ran on GitHub, nothing was installed on my "
          "laptop. (45 seconds)")
card(s, 0.6, 1.5, 3.9, 4.9, "Simulator", [
    "ChampSim, DPC-4 fork, commit 6513c5c", "Unmodified DPC-4 baseline config", "1 core, 50M warm-up + 200M measured",
    "Built in Docker, run on GitHub Actions"])
card(s, 4.7, 1.5, 3.9, 4.9, "Traces fixed before results", [
    "Seeded script, file names only", "8 per suite: 5 training + 3 held-out", "Frozen at git tag trace-list-v1",
    "Pre-set rule: replace if baseline MPKI < 0.1"])
card(s, 8.8, 1.5, 3.9, 4.9, "Final set", [
    f"{N} traces", "  ".join(f"{SL[x]} {n(x)}" for x in SUITES),
    "SPEC17 lost 3: most SPEC traces have almost no LLC misses left", "Mean share per suite + 95% bootstrap interval"])

# 5 ------------------------------------------------------------ dump+rules
s = slide("Method 2: miss dump and rule-based classifier",
          "I added ten lines to ChampSim that write one record per miss: cycle, instruction pointer, address, type, and "
          "whether a prefetch was already in flight. Then for each instruction I look at the steps between its "
          "accesses. Two equal unit steps is a stream; equal non-unit steps is a stride; and so on. A miss that found "
          "its prefetch still in flight is a late prefetch. (60 seconds)")
text(s, 0.6, 1.4, 5.2, 1.2, [
    "Dump: 10 added lines in cache.cc, observe-only.",
    "One 48-byte record per miss: cycle, PC, address, type, in-flight request."], size=17, color=GREY)
rules = [("Late prefetch", "prefetch for the line was still in flight"),
         ("Page-cross", "regular step that leaves the 4 KB page"),
         ("Stream", "two steps of +1 / -1 line in a row"),
         ("Constant stride", "same non-unit step twice"),
         ("Delta-set", "one of the instruction's frequent steps"),
         ("Long reuse", "no pattern; line was seen before"),
         ("Indirect / pointer chase", "no pattern, first touch; split by timing"),
         ("Cold", "no pattern, first touch"),
         ("Code", "instruction fetch, not a data access")]
y = 1.4
for a, b in rules:
    text(s, 6.2, y, 2.9, 0.45, [a], size=16, bold=True)
    text(s, 9.1, y, 4.0, 0.45, [b], size=16, color=GREY)
    y += 0.58
card(s, 0.6, 3.0, 5.2, 3.4, "Remaining misses", [
    "= LLC demand misses + late prefetches",
    "A late prefetch is booked by the simulator as a prefetch miss, but the program still waits for it."], size=17)

# 6 ------------------------------------------------------------ validation
s = slide("Can the tool be trusted? Two checks",
          "First, the dump must not disturb the experiment: all 32 traces gave exactly the same cycle count with and "
          "without it. Second, the classifier must give the right answer where the answer is known: I generated eight "
          "synthetic traces, each with one pattern. Most classes are above 98 percent. Indirect is the weakest, because "
          "without data values I can only separate it from pointer chasing by timing. (45 seconds)")
card(s, 0.6, 1.5, 5.6, 2.3, "1. The dump does not perturb", [
    "32 of 32 traces: identical cycle count with and without the dump",
    "Dump's LLC miss count = ChampSim's own count"], size=17)
card(s, 0.6, 4.0, 5.6, 2.4, "2. Known patterns are recognised", [
    "8 synthetic traces, one pattern each, same simulator and classifier",
    "Weakest: indirect (timing-only separation)"], size=17)
pur = [("Stream", purity("synth_stream", "stream")), ("Constant stride", purity("synth_stride", "stride")),
       ("Delta-set", purity("synth_deltaset", "deltaset")), ("Pointer chase", purity("synth_chase", "chase")),
       ("Cold", purity("synth_cold", "cold")), ("Long reuse", purity("synth_reuse", "reuse")),
       ("Indirect", purity("synth_indirect", "indirect"))]
text(s, 6.7, 1.45, 6, 0.5, ["Purity on synthetic traces (share given the intended class)"], size=16, bold=True)
y = 2.05
for name, v in pur:
    text(s, 6.7, y, 2.4, 0.4, [name], size=16)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.1), Inches(y + 0.08), Inches(3.0 * v / 100), Inches(0.3))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT if v < 95 else NAVY
    bar.line.fill.background()
    text(s, 9.15 + 3.0 * v / 100, y, 0.9, 0.4, [f"{v:.0f}%"], size=15, color=GREY)
    y += 0.6

# 7 ------------------------------------------------------------ result fig
s = slide("Result: the dominant remaining miss differs by suite",
          "This is the main result. Each bar is one suite; colours are classes. AI-ML is mostly orange: late prefetch. "
          "Graph is mostly grey: long reuse. Google has no dominant colour and a large purple block of instruction "
          "misses. SPEC is a mixture. (50 seconds)")
s.shapes.add_picture(str(STUDY / "fig1_class_share_by_suite.png"), Inches(0.4), Inches(1.5), width=Inches(9.0))
text(s, 9.7, 1.8, 3.3, 5, [
    (f"AI-ML: {share('ai-ml', 'late'):.0f}% late prefetch", {"bold": True, "color": NAVY}),
    (f"Graph: {share('Graph', 'reuse'):.0f}% long reuse", {"bold": True, "color": NAVY}),
    (f"Google: no majority; {share('gtrace_v2', 'code'):.0f}% code misses", {"bold": True, "color": NAVY}),
    (f"SPEC17: mixed, only {n('SPEC17')} traces", {"bold": True, "color": NAVY}),
], size=18, gap=18)

# 8 --------------------------------------------------------- result detail
s = slide("Result: what each suite needs",
          "Reading the classes as opportunities. AI-ML: the pattern is already predicted, it just arrives late, so the "
          "fix is timeliness, more prefetch distance. Graph: misses return to data seen before in irregular order, so a "
          "temporal prefetcher that remembers addresses is the direction. Google: spread over many instructions and "
          "classes; a large part is instruction-side and a data prefetcher cannot touch it. (60 seconds)")
card(s, 0.6, 1.5, 3.9, 4.9, "AI-ML", [top("ai-ml"), "Pattern is predicted, but data arrives late.", "Needs: timeliness (more prefetch distance)."])
card(s, 4.7, 1.5, 3.9, 4.9, "Graph", [top("Graph"), "Irregular returns to data seen before.", "Needs: temporal (address-correlating) prefetching; likely indirect in origin."])
card(s, 8.8, 1.5, 3.9, 4.9, "Google", [top("gtrace_v2", 4), "Misses spread over many instructions.", "No single data-side fix; a large part is on the instruction side."])

# 9 ----------------------------------------------------------------- limits
s = slide("Limits and honest reporting",
          "I want to be clear about what this study cannot claim. It is a pilot with wide confidence intervals. It sees "
          "addresses only, so indirect accesses to data seen before are counted as long reuse. I added the code class "
          "after the first run showed unmatched misses in Google traces; nothing else changed and I report that. And "
          "the results hold for this baseline and window only. (45 seconds)")
text(s, 0.6, 1.5, 12, 5.2, [
    (f"Pilot: {N} traces, 200M instructions each. Intervals are wide; SPEC17 has {n('SPEC17')} usable traces.", B),
    ("Addresses only: indirect vs pointer chase is split by timing; long reuse absorbs indirect accesses to old data.", B),
    ("Delta-set rule is broad (any step with a 5% share).", B),
    ("One classifier addition after the first run: the code class. No other rule or threshold changed; stated in the report.", B),
    ("Valid for this ChampSim commit, the DPC-3 Berti, one core, full bandwidth, 50M + 200M window.", B),
    ("Kept fixed: commit, trace list (git tag), train / held-out split, replacement rule, thresholds.", {"bullet": True, "bold": True}),
], size=20, gap=14)

# 10 ------------------------------------------------------------ conclusion
s = slide("Conclusion and demo",
          "To conclude: the remaining misses are not one problem. Each suite has its own dominant class, so a prefetcher "
          "tuned for one suite should not be expected to help another. Everything is public and one command regenerates "
          "the figures. I will now show the repository and run that command. (40 seconds, then demo)")
text(s, 0.6, 1.5, 7.0, 5, [
    ("Remaining misses under Berti + Pythia are not one problem.", {"bold": True, "size": 24}),
    ("AI-ML: late prefetches. Graph: long reuse. Google: many small classes plus code misses.", B),
    ("A design tuned for one suite's dominant class should not be expected to help another.", B),
    ("Next: more traces, a no-prefetcher run for coverage, a data-value-aware dump.", B),
], size=20, gap=14)
card(s, 8.0, 1.6, 4.8, 4.6, "Demo", [
    "github.com/Aadildar1/uncovered-miss-taxonomy",
    "bash scripts/reproduce.sh",
    "Regenerates every table and figure from the per-trace data.",
    "Public, MIT licence, release tag v1.0."], size=17)

out = Path(sys.argv[1])
out.parent.mkdir(parents=True, exist_ok=True)
prs.save(out)
print("wrote", out, "slides:", count[0])
