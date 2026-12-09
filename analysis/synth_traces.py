"""Generate small synthetic ChampSim traces, each with one known access pattern.

These are the "micro-benchmarks with known patterns" used to check the
classifier: we know the right answer for every trace because we built it.

Each trace is a loop. One iteration = the pattern's load(s), a few register-only
filler instructions, and a taken branch. Records follow ChampSim's `input_instr`
layout (64 bytes).

Usage:  python analysis/synth_traces.py OUTDIR [iterations]
"""
import lzma
import sys
from pathlib import Path

import numpy as np

INSTR = np.dtype([
    ("ip", "<u8"), ("is_branch", "u1"), ("branch_taken", "u1"),
    ("dreg", "u1", (2,)), ("sreg", "u1", (4,)),
    ("dmem", "<u8", (2,)), ("smem", "<u8", (4,)),
])
assert INSTR.itemsize == 64

LINE = 64
REG_IP, REG_FLAGS = 26, 25          # ChampSim's special register numbers
R_BASE, R_VAL, R_IDX, R_TMP = 10, 11, 12, 13
FILLERS = 5
SEED = 20261209


def loop(loads, n_iter):
    """Build a trace. `loads` is a list of (pc, addresses[n_iter], src_reg, dst_reg)."""
    per_iter = len(loads) + FILLERS + 1
    t = np.zeros(n_iter * per_iter, dtype=INSTR)
    for k, (pc, addrs, src, dst) in enumerate(loads):
        row = t[k::per_iter]
        row["ip"] = pc
        row["sreg"][:, 0] = src
        row["dreg"][:, 0] = dst
        row["smem"][:, 0] = addrs
    for f in range(FILLERS):
        row = t[len(loads) + f::per_iter]
        row["ip"] = 0x401000 + 4 * f
        row["sreg"][:, 0] = R_TMP
        row["dreg"][:, 0] = R_TMP
    br = t[per_iter - 1::per_iter]
    br["ip"] = 0x401100
    br["is_branch"] = 1
    br["branch_taken"] = 1
    br["sreg"][:, 0] = REG_IP
    br["sreg"][:, 1] = REG_FLAGS
    br["dreg"][:, 0] = REG_IP
    return t


def patterns(n):
    rng = np.random.default_rng(SEED)
    i = np.arange(n, dtype=np.uint64)
    base = np.uint64(0x10_0000_0000)
    big = 1 << 22                                   # 4M lines = 256 MB of address space

    def lines(x):
        return base + np.asarray(x, dtype=np.uint64) * np.uint64(LINE)

    out = {}
    # every line in order: the textbook stream
    out["stream"] = loop([(0x400100, lines(i), R_BASE, R_VAL)], n)
    # constant stride of 5 lines
    out["stride"] = loop([(0x400200, lines(i * 5), R_BASE, R_VAL)], n)
    # a repeating set of deltas: +2, +7, +1, +12 lines
    out["deltaset"] = loop([(0x400300, lines(np.cumsum(np.tile([2, 7, 1, 12], n // 4 + 1)[:n])), R_BASE, R_VAL)], n)
    # stride of 96 lines: every access lands in a new 4 KB page
    out["pagecross"] = loop([(0x400400, lines(i * 96), R_BASE, R_VAL)], n)
    # A[B[i]]: a sequential index load feeds a random, never-repeating gather
    gather = rng.permutation(big)[:n]
    out["indirect"] = loop([
        (0x400500, np.uint64(0x20_0000_0000) + i * np.uint64(8), R_BASE, R_IDX),
        (0x400504, lines(gather), R_IDX, R_VAL),
    ], n)
    # pointer chase: each address depends on the value loaded by the previous one
    out["chase"] = loop([(0x400600, lines(rng.permutation(big)[:n]), R_VAL, R_VAL)], n)
    # long reuse: the same 120,000 lines (7.3 MB, larger than the LLC) again and again
    ring = rng.permutation(big)[:120_000]
    out["reuse"] = loop([(0x400700, lines(np.resize(ring, n)), R_BASE, R_VAL)], n)
    # cold: first touches spread over 4096 different instructions, no pattern per instruction
    cold = loop([(0, lines(rng.permutation(big)[:n]), R_BASE, R_VAL)], n)
    cold["ip"][0::FILLERS + 2] = 0x500000 + 4 * rng.integers(0, 4096, n)
    out["cold"] = cold
    return out


def main():
    outdir = Path(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 600_000
    outdir.mkdir(parents=True, exist_ok=True)
    for name, trace in patterns(n).items():
        path = outdir / f"synth_{name}.champsimtrace.xz"
        with lzma.open(path, "wb", preset=1) as fh:
            fh.write(trace.tobytes())
        print(f"{path.name}: {len(trace)} instructions")


if __name__ == "__main__":
    main()
