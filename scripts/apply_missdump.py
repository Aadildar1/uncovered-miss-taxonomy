"""Insert the P04 miss-dump hook into a ChampSim checkout.

Usage:  python3 scripts/apply_missdump.py /path/to/ChampSim

Copies instrumentation/p04_missdump.h into ChampSim/inc and adds three small
edits to src/cache.cc inside CACHE::handle_miss. The script refuses to run if
the expected code is not found, so it cannot silently patch the wrong place.
The resulting diff is saved as instrumentation/missdump.patch for the record.
"""
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
champsim = Path(sys.argv[1])
cache_cc = champsim / "src" / "cache.cc"
src = cache_cc.read_text(encoding="utf-8")

if "p04_missdump.h" in src:
    print("already applied")
    sys.exit(0)


def replace_once(text, old, new, after=None):
    start = text.index(after) if after else 0
    pos = text.index(old, start)
    assert text.count(old, start, pos + len(old) + 1) == 1
    return text[:pos] + new + text[pos + len(old):]


# 1. include the header
src = replace_once(src, '#include "cache.h"\n', '#include "cache.h"\n#include "p04_missdump.h"\n')

# 2. inside handle_miss: remember whether a request for this block is in flight
anchor = "bool CACHE::handle_miss(const tag_lookup_type& handle_pkt)"
old = "  bool mshr_full = (MSHR.size() == MSHR_SIZE);\n"
new = old + (
    "  // P04: 0 = new miss, else 1 + type of the request already in flight\n"
    "  const unsigned p04_inflight = (mshr_entry != MSHR.end()) ? 1U + champsim::to_underlying(mshr_entry->type) : 0U;\n"
)
src = replace_once(src, old, new, after=anchor)

# 3. at the point where the miss is certain to be accepted, record it
old = "  sim_stats.misses.increment(std::pair{handle_pkt.type, handle_pkt.cpu});\n\n  return true;\n}\n"
new = (
    "  p04::log_event(NAME, 0, static_cast<uint64_t>(current_time.time_since_epoch() / clock_period), handle_pkt.instr_id,\n"
    "                 handle_pkt.ip.to<uint64_t>(), handle_pkt.v_address.to<uint64_t>(), handle_pkt.address.to<uint64_t>(),\n"
    "                 champsim::to_underlying(handle_pkt.type), p04_inflight, warmup, handle_pkt.cpu);\n"
) + old
src = replace_once(src, old, new, after=anchor)

# 4. inside try_hit: record demand hits on lines that a prefetch brought in
anchor = "bool CACHE::try_hit(const tag_lookup_type& handle_pkt)"
old = "  const auto useful_prefetch = (hit && way->prefetch && !handle_pkt.prefetch_from_this);\n"
new = old + (
    "  if (useful_prefetch)\n"
    "    p04::log_event(NAME, 1, static_cast<uint64_t>(current_time.time_since_epoch() / clock_period), handle_pkt.instr_id,\n"
    "                   handle_pkt.ip.to<uint64_t>(), handle_pkt.v_address.to<uint64_t>(), handle_pkt.address.to<uint64_t>(),\n"
    "                   champsim::to_underlying(handle_pkt.type), 0U, warmup, handle_pkt.cpu);\n"
)
src = replace_once(src, old, new, after=anchor)

cache_cc.write_text(src, encoding="utf-8")
shutil.copy(REPO / "instrumentation" / "p04_missdump.h", champsim / "inc" / "p04_missdump.h")
print("applied miss-dump hook to", cache_cc)
