// P04 miss dump: records the misses, and the demand hits on prefetched lines,
// of selected caches (first-level data cache, second-level cache and LLC by default).
//
// It only observes. It never changes a packet, a queue or a statistic, so the
// simulated machine behaves exactly as without it. Logging is off unless the
// environment variable P04_DUMP names an output file.
//
//   P04_DUMP=/path/out.bin.gz    output file (gzip-compressed binary records)
//   P04_DUMP_CACHE=cpu0_L1D,cpu0_L2C,LLC  comma-separated cache names (the default)
//
// One 48-byte little-endian record per event:
//   u64 cycle      simulated cycle of the event
//   u64 instr_id   id of the instruction that caused it (0 for prefetches)
//   u64 ip         instruction pointer of the load/store (0 for prefetches)
//   u64 vaddr      virtual address  (0 when the request carries none)
//   u64 paddr      physical address
//   u8  type       0 LOAD, 1 RFO, 2 PREFETCH, 3 WRITE, 4 TRANSLATION
//   u8  inflight   misses only: 0 = new miss; otherwise 1 + type of the request
//                  already in flight for this block (3 = a prefetch was on its way)
//   u8  warmup     1 during warm-up, 0 during the measured phase
//   u8  cpu
//   u8  cache      position of the cache in P04_DUMP_CACHE (0 = first name)
//   u8  kind       0 = miss, 1 = hit on a line that a prefetch brought in
//   u16 reserved
#ifndef P04_MISSDUMP_H
#define P04_MISSDUMP_H

#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <vector>
#include <zlib.h>

namespace p04
{
struct record {
  uint64_t cycle;
  uint64_t instr_id;
  uint64_t ip;
  uint64_t vaddr;
  uint64_t paddr;
  uint8_t type;
  uint8_t inflight;
  uint8_t warmup;
  uint8_t cpu;
  uint8_t cache;
  uint8_t kind;
  uint16_t reserved;
};
static_assert(sizeof(record) == 48, "record layout must stay 48 bytes");

struct sink {
  gzFile file = nullptr;
  std::vector<std::string> cache_names{"cpu0_L1D", "cpu0_L2C", "LLC"};
  bool enabled = false;

  sink()
  {
    const char* path = std::getenv("P04_DUMP");
    if (path == nullptr || *path == 0)
      return;
    const char* names = std::getenv("P04_DUMP_CACHE");
    if (names != nullptr && *names != 0) {
      cache_names.clear();
      const std::string all{names};
      std::size_t start = 0;
      while (start <= all.size()) {
        const std::size_t end = std::min(all.find(',', start), all.size());
        cache_names.push_back(all.substr(start, end - start));
        start = end + 1;
      }
    }
    file = gzopen(path, "wb1");
    enabled = (file != nullptr);
  }
  ~sink()
  {
    if (file != nullptr)
      gzclose(file);
  }
};

inline sink& the_sink()
{
  static sink s;
  return s;
}

inline void log_event(const std::string& cache, unsigned kind, uint64_t cycle, uint64_t instr_id, uint64_t ip, uint64_t vaddr, uint64_t paddr,
                      unsigned type, unsigned inflight, bool warmup, unsigned cpu)
{
  sink& s = the_sink();
  if (!s.enabled)
    return;
  std::size_t idx = 0;
  while (idx < s.cache_names.size() && s.cache_names[idx] != cache)
    ++idx;
  if (idx == s.cache_names.size())
    return;
  record r{};
  r.cycle = cycle;
  r.instr_id = instr_id;
  r.ip = ip;
  r.vaddr = vaddr;
  r.paddr = paddr;
  r.type = static_cast<uint8_t>(type);
  r.inflight = static_cast<uint8_t>(inflight);
  r.warmup = warmup ? 1 : 0;
  r.cpu = static_cast<uint8_t>(cpu);
  r.cache = static_cast<uint8_t>(idx);
  r.kind = static_cast<uint8_t>(kind);
  gzwrite(s.file, &r, sizeof(r));
}
} // namespace p04

#endif
