"""Rule-based classifier for the LLC misses that remain under the DPC-4 baseline.

Input: one miss dump (instrumentation/p04_missdump.h) holding
  * first-level data cache events: demand misses and demand hits on prefetched
    lines. Together these are the lines an instruction would have missed with
    no prefetcher, so they show each instruction's full access pattern;
  * LLC misses, the misses we want to explain.

Every first-level event gets a BASE class from the address pattern of its own
instruction (same instruction pointer, in program order):

  stream    this step and the previous step are both +1 or -1 line
  stride    this step equals the previous step, and is not a unit step
  deltaset  this step is one of the instruction's frequent steps
  reuse     no pattern, but the line was already touched earlier in the run
  indirect  no pattern, first touch, and issued close in time to the previous
            access of the same instruction (independent accesses, as in A[B[i]])
  chase     no pattern, first touch, close in program order to the previous
            access but far in time (each access waits for the one before)
  cold      no pattern, first touch, nothing else can be said

Each LLC demand miss inherits the base class of its first-level event, and two
observations about the prefetchers may override it to give the FINAL class:

  late       the prefetchers had already asked for the line, but too late: the
             demand access found that prefetch still in flight, and the prefetch
             itself had missed the LLC. These are counted as LLC misses that
             still cost time, although ChampSim books them as prefetch misses
  pagecross  a regular step (stream, stride, deltaset) that left the 4 KB page

LLC demand misses caused by fetching instructions rather than data are counted
separately as "code"; a data prefetcher cannot be expected to cover them.

All thresholds are named constants below and are fixed for every trace.
"""
import csv
import sys
from pathlib import Path

import numpy as np

from dumpio import L1D, L2C, LLC, LOAD, PREFETCH, RFO, WRITE, read_dump

LINE_BITS, PAGE_BITS = 6, 12
MIN_EVENTS_FOR_DELTASET = 16     # an instruction needs this many events before its steps count as "frequent"
FREQUENT_DELTA_SHARE = 0.05      # a step is frequent if it is at least this share of the instruction's steps
MAX_DELTASET_LINES = 4096        # steps larger than this many lines are never a "pattern"
CLOSE_INSTRUCTIONS = 512         # two accesses this close in program order could be in flight together
SERIAL_CYCLES = 150              # ... and are serial if they were still issued this many cycles apart
LATE_WINDOW_CYCLES = 2000        # a demand "waited on a prefetch" if that prefetch missed the LLC this recently

BASE = ["stream", "stride", "deltaset", "reuse", "indirect", "chase", "cold"]
FINAL = ["late", "pagecross"] + BASE
B = {name: i for i, name in enumerate(BASE)}


def base_classes(ev):
    """Base class (index into BASE) and page-crossing flag for each first-level event."""
    n = len(ev)
    line = (ev["vaddr"] >> LINE_BITS).astype(np.int64)
    order = np.lexsort((ev["instr_id"], ev["ip"]))          # by instruction, then program order
    ip, ln = ev["ip"][order], line[order]
    same = np.zeros(n, dtype=bool)
    same[1:] = ip[1:] == ip[:-1]

    d1 = np.zeros(n, dtype=np.int64)                         # step from the previous access
    d1[1:] = ln[1:] - ln[:-1]
    d1[~same] = 0
    d0 = np.zeros(n, dtype=np.int64)                         # the step before that
    d0[1:] = d1[:-1]
    same2 = np.zeros(n, dtype=bool)
    same2[1:] = same[:-1] & same[1:]

    stream = same2 & (np.abs(d1) == 1) & (np.abs(d0) == 1)
    stride = same2 & (d1 == d0) & (d1 != 0) & ~stream

    # frequent steps per instruction
    _, pc_idx, pc_count = np.unique(ip, return_inverse=True, return_counts=True)
    key = pc_idx.astype(np.int64) * (2 * MAX_DELTASET_LINES + 1) + np.clip(d1, -MAX_DELTASET_LINES, MAX_DELTASET_LINES)
    _, key_idx, key_count = np.unique(key, return_inverse=True, return_counts=True)
    share = key_count[key_idx] / pc_count[pc_idx]
    deltaset = (same & (d1 != 0) & (np.abs(d1) < MAX_DELTASET_LINES) & (share >= FREQUENT_DELTA_SHARE)
                & (pc_count[pc_idx] >= MIN_EVENTS_FOR_DELTASET) & ~stream & ~stride)

    # first touch or reuse, judged in time order over all events
    _, first_idx, inv = np.unique(line, return_index=True, return_inverse=True)
    reuse_time_order = first_idx[inv] != np.arange(n)
    reuse = reuse_time_order[order]

    gap_i = np.zeros(n, dtype=np.int64)
    gap_c = np.zeros(n, dtype=np.int64)
    gap_i[1:] = ev["instr_id"][order][1:].astype(np.int64) - ev["instr_id"][order][:-1].astype(np.int64)
    gap_c[1:] = ev["cycle"][order][1:].astype(np.int64) - ev["cycle"][order][:-1].astype(np.int64)
    close = same & (gap_i < CLOSE_INSTRUCTIONS)

    cls = np.full(n, B["cold"], dtype=np.int8)
    cls[close & (gap_c >= SERIAL_CYCLES)] = B["chase"]
    cls[close & (gap_c < SERIAL_CYCLES)] = B["indirect"]
    cls[reuse] = B["reuse"]
    cls[deltaset] = B["deltaset"]
    cls[stride] = B["stride"]
    cls[stream] = B["stream"]

    prev_page = np.zeros(n, dtype=np.int64)
    prev_page[1:] = ln[:-1] >> (PAGE_BITS - LINE_BITS)
    crossed = same & ((ln >> (PAGE_BITS - LINE_BITS)) != prev_page) & (stream | stride | deltaset)

    out_cls = np.empty(n, dtype=np.int8)
    out_cross = np.empty(n, dtype=bool)
    out_cls[order] = cls
    out_cross[order] = crossed
    return out_cls, out_cross


def classify(path):
    d = read_dump(path)
    demand = (d["type"] == LOAD) | (d["type"] == RFO) | (d["type"] == WRITE)
    measured_all = d["warmup"] == 0
    l1 = d[(d["cache"] == L1D) & demand]
    true_llc = d[(d["cache"] == LLC) & (d["kind"] == 0) & demand & measured_all]

    # late prefetches: a demand miss at L1D or L2 that found a prefetch in flight,
    # where that prefetch had itself missed the LLC shortly before
    pf = d[(d["cache"] == LLC) & (d["kind"] == 0) & (d["type"] == PREFETCH)]
    waited = d[(d["cache"] != LLC) & (d["kind"] == 0) & demand & measured_all & (d["inflight"] == 1 + PREFETCH)]
    pf_key = np.sort(((pf["paddr"] >> LINE_BITS) << np.uint64(32)) | (pf["cycle"] & np.uint64(0xFFFFFFFF)))
    w_key = ((waited["paddr"] >> LINE_BITS) << np.uint64(32)) | (waited["cycle"] & np.uint64(0xFFFFFFFF))
    pos = np.searchsorted(pf_key, w_key, side="right") - 1
    ok = pos >= 0
    hit = np.zeros(len(waited), dtype=bool)
    hit[ok] = ((pf_key[pos[ok]] >> np.uint64(32)) == (w_key[ok] >> np.uint64(32))) &               ((w_key[ok] & np.uint64(0xFFFFFFFF)) - (pf_key[pos[ok]] & np.uint64(0xFFFFFFFF)) <= LATE_WINDOW_CYCLES)
    late = waited[hit]

    llc = np.concatenate([true_llc, late])
    is_late = np.concatenate([np.zeros(len(true_llc), dtype=bool), np.ones(len(late), dtype=bool)])
    result = {"l1_events": int((l1["warmup"] == 0).sum()), "llc_demand_misses": len(true_llc),
              "late_prefetches": len(late), "llc_prefetch_misses": int((pf["warmup"] == 0).sum())}

    cls, crossed = base_classes(l1)
    measured = l1["warmup"] == 0
    for i, name in enumerate(BASE):
        result[f"l1_{name}"] = int(((cls == i) & measured).sum())

    # join each LLC miss to its first-level event: same instruction, same line
    def join_key(a):
        return a["instr_id"] * np.uint64(1000003) + (a["vaddr"] >> LINE_BITS)

    k1 = join_key(l1)
    srt = np.argsort(k1, kind="stable")
    pos = np.searchsorted(k1[srt], join_key(llc))
    pos[pos == len(srt)] = 0
    matched = k1[srt][pos] == join_key(llc) if len(srt) else np.zeros(len(llc), dtype=bool)
    idx = srt[pos] if len(srt) else np.zeros(len(llc), dtype=np.int64)

    final = np.array([FINAL.index(BASE[c]) for c in cls[idx]], dtype=np.int8) if len(llc) else np.zeros(0, dtype=np.int8)
    final[crossed[idx]] = FINAL.index("pagecross")
    final[is_late | (llc["inflight"] == 1 + PREFETCH)] = FINAL.index("late")

    # An LLC demand miss with no first-level data event is not a data access.
    # ChampSim's instruction fetches carry the instruction's own address as the
    # accessed address, so those are recognised as code (instruction) misses.
    code = ~matched & ((llc["vaddr"] >> LINE_BITS) == (llc["ip"] >> LINE_BITS))
    result["llc_unmatched"] = int((~matched).sum())
    result["llc_code"] = int(code.sum())
    for i, name in enumerate(FINAL):
        result[f"llc_{name}"] = int(((final == i) & matched).sum())
    for i, name in enumerate(BASE):
        result[f"llcbase_{name}"] = int(((cls[idx] == i) & matched).sum()) if len(llc) else 0

    # how concentrated the data misses are: instructions needed to cover 50% / 90% of them
    counts = np.sort(np.unique(llc["ip"][matched], return_counts=True)[1])[::-1]
    cum = np.cumsum(counts)
    result["data_miss_ips"] = len(counts)
    for pct in (50, 90):
        result[f"ips_for_{pct}pct"] = int(np.searchsorted(cum, cum[-1] * pct / 100) + 1) if len(counts) else 0
    return result


def main():
    out = Path(sys.argv[1])
    rows = []
    for p in sys.argv[2:]:
        r = {"trace": Path(p).name.replace(".bin.gz", "")}
        r.update(classify(p))
        rows.append(r)
        n = max(r["llc_demand_misses"] + r["late_prefetches"], 1)
        top = sorted(((r[f"llc_{c}"], c) for c in FINAL), reverse=True)[:3]
        print(f"{r['trace'][:34]:34s} llc={r['llc_demand_misses']:8d} late={r['late_prefetches']:7d} " + "  ".join(f"{c} {100 * v / n:.0f}%" for v, c in top))
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
