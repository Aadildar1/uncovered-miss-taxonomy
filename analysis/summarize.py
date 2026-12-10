"""Turn per-trace classifier output into tables and figures.

Usage:  python analysis/summarize.py OUT_DIR RUN_DIR [RUN_DIR ...]
  OUT_DIR  where tables (CSV) and figures (PNG) are written
  RUN_DIR  folders with one <trace>.csv (from classify.py) and one ChampSim
           output .txt per trace

Only traces listed in configs/traces_final.csv are used (the frozen list after
the replacement rule, see analysis/apply_replacements.py).

Per trace, a class share is: misses of that class / all remaining misses, where
"remaining misses" = LLC demand misses + late prefetches. Per suite we report
the mean share over traces with a 95% bootstrap confidence interval (traces
resampled with replacement, 10,000 times, fixed seed).
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CLASSES = ["stream", "stride", "deltaset", "pagecross", "late", "indirect", "chase", "reuse", "cold", "code", "other"]
LABELS = {"stream": "Stream", "stride": "Constant stride", "deltaset": "Delta-set", "pagecross": "Page-cross",
          "late": "Late prefetch", "indirect": "Indirect (independent)", "chase": "Pointer chase (serial)",
          "reuse": "Long reuse", "cold": "Cold", "code": "Instruction fetch (code)",
          "other": "Unclassified"}
COLORS = {"stream": "#0072B2", "stride": "#56B4E9", "deltaset": "#009E73", "pagecross": "#F0E442", "late": "#E69F00",
          "indirect": "#D55E00", "chase": "#CC79A7", "reuse": "#7F7F7F", "cold": "#222222", "code": "#B8A1D9", "other": "#DDDDDD"}
SUITES = ["SPEC17", "ai-ml", "gtrace_v2", "Graph"]
SUITE_LABELS = {"SPEC17": "SPEC17", "ai-ml": "AI-ML", "gtrace_v2": "Google", "Graph": "Graph"}
EXT = re.compile(r"\.(champsimtrace|champsim|trace)\.(xz|gz)$")
N_BOOT, SEED = 10_000, 20261209


def stem(path):
    return EXT.sub("", path).replace("/", "_")


def load(run_dirs):
    study = {}
    with open(ROOT / "configs" / "traces_final.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            study[stem(r["path"])] = r
    stats = {}
    txts = [t for d in run_dirs for t in sorted(d.glob("*.txt"))]
    csvs = [c for d in run_dirs for c in sorted(d.glob("*.csv"))]
    for txt in txts:
        text = txt.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^== trace: (\S+)", text, re.M)
        if not m:
            continue
        ipc = re.search(r"Simulation complete CPU 0 instructions: (\d+) cycles: (\d+) cumulative IPC: ([\d.]+)", text)
        ld = re.search(r"cpu0->LLC LOAD\s+ACCESS:\s+\d+ HIT:\s+\d+ MISS:\s+(\d+)", text)
        rfo = re.search(r"cpu0->LLC RFO\s+ACCESS:\s+\d+ HIT:\s+\d+ MISS:\s+(\d+)", text)
        if ipc:
            stats[stem(m.group(1))] = {"instructions": int(ipc.group(1)), "ipc": float(ipc.group(3)),
                                       "llc_load_misses": int(ld.group(1)) if ld else 0,
                                       "llc_rfo_misses": int(rfo.group(1)) if rfo else 0}
    rows = []
    for f in csvs:
        with open(f, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                key = r["trace"]
                if key not in study or key not in stats:
                    continue
                total = int(r["llc_demand_misses"]) + int(r["late_prefetches"])
                row = {"trace": key, "suite": study[key]["suite"], "role": study[key]["role"],
                       "application": study[key]["application"], **stats[key], "remaining_misses": total,
                       "late_prefetches": int(r["late_prefetches"])}
                row["remaining_mpki"] = 1000 * total / row["instructions"]
                row["llc_load_mpki"] = 1000 * row["llc_load_misses"] / row["instructions"]
                code = int(r.get("llc_code", 0))
                counts = {c: int(r[f"llc_{c}"]) for c in CLASSES[:-2]}
                counts["code"], counts["other"] = code, int(r["llc_unmatched"]) - code
                for c in CLASSES:
                    row[f"share_{c}"] = counts[c] / total if total else 0.0
                for k in ("data_miss_ips", "ips_for_50pct", "ips_for_90pct"):
                    row[k] = int(r.get(k, 0))
                rows.append(row)
    rows.sort(key=lambda r: (SUITES.index(r["suite"]), r["role"] != "train", r["trace"]))   # same order on every system
    return rows


def boot_ci(values, rng):
    v = np.asarray(values, dtype=float)
    if len(v) < 2:
        return float(v.mean()) if len(v) else 0.0, float("nan"), float("nan")
    means = v[rng.integers(0, len(v), (N_BOOT, len(v)))].mean(axis=1)
    return float(v.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def main():
    out, run_dirs = Path(sys.argv[1]), [Path(a) for a in sys.argv[2:]]
    out.mkdir(parents=True, exist_ok=True)
    rows = load(run_dirs)
    rng = np.random.default_rng(SEED)
    # the catch-all class is shown only if anything fell into it
    classes = [c for c in CLASSES if c != "other" or any(r["share_other"] > 0 for r in rows)]

    with open(out / "per_trace.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    summary = []
    for role in ("train", "heldout", "all"):
        for suite in SUITES:
            sel = [r for r in rows if r["suite"] == suite and (role == "all" or r["role"] == role)]
            for c in classes:
                mean, lo, hi = boot_ci([r[f"share_{c}"] for r in sel], rng)
                mpki = float(np.mean([r[f"share_{c}"] * r["remaining_mpki"] for r in sel])) if sel else 0.0
                summary.append({"role": role, "suite": suite, "class": c, "n_traces": len(sel),
                                "mean_share": round(mean, 4), "ci95_low": round(lo, 4), "ci95_high": round(hi, 4),
                                "mean_class_mpki": round(mpki, 4)})
    with open(out / "suite_summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)

    def get(role, suite, c, field):
        return next(s[field] for s in summary if s["role"] == role and s["suite"] == suite and s["class"] == c)

    # Figure 1: mean class share per suite (all study traces)
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=200)
    bottom = np.zeros(len(SUITES))
    for c in classes:
        vals = np.array([100 * get("all", s, c, "mean_share") for s in SUITES])
        ax.bar([SUITE_LABELS[s] for s in SUITES], vals, bottom=bottom, color=COLORS[c], label=LABELS[c], edgecolor="white", linewidth=0.6)
        bottom += vals
    n = {s: get("all", s, "stream", "n_traces") for s in SUITES}
    ax.set_ylabel("Mean share of remaining LLC misses (%)")
    ax.set_title("What remains after Berti (L1D) and Pythia (L2), by suite")
    ax.set_xticks(range(len(SUITES)), [f"{SUITE_LABELS[s]}\n(n={n[s]})" for s in SUITES])
    ax.set_ylim(0, 100)
    ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig1_class_share_by_suite.png")
    plt.close(fig)

    # Figure 2: mean share with 95% CI, one panel per suite
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.8), dpi=200, sharey=True)
    for ax, s in zip(axes, SUITES):
        m = np.array([100 * get("all", s, c, "mean_share") for c in classes])
        lo = np.array([100 * get("all", s, c, "ci95_low") for c in classes])
        hi = np.array([100 * get("all", s, c, "ci95_high") for c in classes])
        y = np.arange(len(classes))
        ax.barh(y, m, color=[COLORS[c] for c in classes], edgecolor="white")
        ax.errorbar(m, y, xerr=[np.clip(m - lo, 0, None), np.clip(hi - m, 0, None)], fmt="none", ecolor="black", capsize=2, linewidth=0.8)
        ax.set_title(f"{SUITE_LABELS[s]} (n={n[s]})", fontsize=10)
        ax.set_yticks(y, [LABELS[c] for c in classes], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlabel("Share of remaining misses (%)", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Class shares with 95% bootstrap confidence intervals over traces", fontsize=11)
    fig.tight_layout()
    fig.savefig(out / "fig2_class_share_ci.png")
    plt.close(fig)

    # Figure 3: per-trace shares, sorted by suite
    order = sorted(rows, key=lambda r: (SUITES.index(r["suite"]), r["role"] != "train", r["application"]))
    fig, ax = plt.subplots(figsize=(12, 4.6), dpi=200)
    bottom = np.zeros(len(order))
    for c in classes:
        vals = np.array([100 * r[f"share_{c}"] for r in order])
        ax.bar(range(len(order)), vals, bottom=bottom, color=COLORS[c], label=LABELS[c], edgecolor="white", linewidth=0.3)
        bottom += vals
    ax.set_xticks(range(len(order)), [f"{r['application'][:16]}{'*' if r['role'] == 'heldout' else ''}" for r in order], rotation=75, ha="right", fontsize=6.5)
    for k in range(1, len(order)):
        if order[k]["suite"] != order[k - 1]["suite"]:
            ax.axvline(k - 0.5, color="black", linewidth=0.8, linestyle=":")
    ax.set_ylabel("Share of remaining LLC misses (%)")
    ax.set_title("Per-trace class shares (suites left to right: SPEC17, AI-ML, Google, Graph; * = held-out)")
    ax.set_ylim(0, 100)
    ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig3_per_trace.png")
    plt.close(fig)

    # Figure 4: opportunity in absolute terms (misses per 1000 instructions)
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=200)
    bottom = np.zeros(len(SUITES))
    for c in classes:
        vals = np.array([get("all", s, c, "mean_class_mpki") for s in SUITES])
        ax.bar([SUITE_LABELS[s] for s in SUITES], vals, bottom=bottom, color=COLORS[c], label=LABELS[c], edgecolor="white", linewidth=0.6)
        bottom += vals
    ax.set_ylabel("Remaining misses per 1,000 instructions (mean)")
    ax.set_title("Where the remaining misses are, in absolute terms")
    ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig4_class_mpki_by_suite.png")
    plt.close(fig)

    print(f"traces: {len(rows)}")
    for role in ("train", "heldout", "all"):
        for s in SUITES:
            top = sorted(((get(role, s, c, "mean_share"), c) for c in classes), reverse=True)[:3]
            print(f"{role:8s} {s:10s} n={get(role, s, 'stream', 'n_traces')}  " + "  ".join(f"{c} {100 * v:.0f}%" for v, c in top))


if __name__ == "__main__":
    main()
