"""Read and write P04 miss-dump files (see instrumentation/p04_missdump.h)."""
import gzip

import numpy as np

RECORD = np.dtype([
    ("cycle", "<u8"), ("instr_id", "<u8"), ("ip", "<u8"), ("vaddr", "<u8"),
    ("paddr", "<u8"), ("type", "u1"), ("inflight", "u1"), ("warmup", "u1"),
    ("cpu", "u1"), ("cache", "u1"), ("kind", "u1"), ("reserved", "<u2"),
])
assert RECORD.itemsize == 48

LOAD, RFO, PREFETCH, WRITE, TRANSLATION = range(5)
L1D, L2C, LLC = range(3)          # cache positions in the default P04_DUMP_CACHE list
TYPE_NAMES = ["LOAD", "RFO", "PREFETCH", "WRITE", "TRANSLATION"]


def read_dump(path):
    """Return all records of a dump as a numpy structured array."""
    with gzip.open(path, "rb") as fh:
        data = fh.read()
    usable = len(data) - len(data) % RECORD.itemsize
    return np.frombuffer(data[:usable], dtype=RECORD)


def write_dump(path, records):
    with gzip.open(path, "wb", compresslevel=1) as fh:
        fh.write(np.asarray(records, dtype=RECORD).tobytes())


if __name__ == "__main__":
    import sys

    d = read_dump(sys.argv[1])
    print(f"records: {len(d)}  (warm-up {int(d['warmup'].sum())}, measured {int((d['warmup'] == 0).sum())})")
    for c in np.unique(d["cache"]):
        ev = d[(d["warmup"] == 0) & (d["cache"] == c)]
        print(f"cache #{c}: misses {int((ev['kind'] == 0).sum())}, demand hits on prefetched lines {int((ev['kind'] == 1).sum())}")
    m = d[(d["warmup"] == 0) & (d["kind"] == 0) & (d["cache"] == d["cache"].max())]
    print("misses of the last cache in the list, by type:")
    for t, name in enumerate(TYPE_NAMES):
        sel = m[m["type"] == t]
        if len(sel):
            print(f"  {name:11s} misses {len(sel):9d}  merged into in-flight request {int((sel['inflight'] > 0).sum()):8d}"
                  f"  (in-flight prefetch {int((sel['inflight'] == 1 + PREFETCH).sum())})"
                  f"  with vaddr {int((sel['vaddr'] != 0).sum())}  with ip {int((sel['ip'] != 0).sum())}")
    if len(m):
        print(f"  cycles {int(m['cycle'].min())} .. {int(m['cycle'].max())}; distinct load IPs {len(np.unique(m['ip'][m['type'] == LOAD]))}")
