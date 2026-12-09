"""Apply the pre-registered replacement rule (docs/trace-selection.md, step 7).

Usage:  python analysis/apply_replacements.py RUN_DIR [RUN_DIR ...]
  RUN_DIR  folders holding ChampSim output .txt files (baseline or miss-dump
           binary; both simulate the identical machine)

Reads configs/traces_study.csv, looks only at each trace's baseline LLC
demand-load misses per 1,000 instructions (MPKI), and writes
configs/traces_final.csv plus a short log on the screen.

Per suite, study traces are visited in pick order. A trace with no simulation
result, or with MPKI below the threshold, is replaced by the next unused reserve
of its suite, which takes over its role (train or heldout). A reserve that is
itself below the threshold is skipped. If the reserves run out, the trace is
dropped and the suite keeps fewer traces. Class shares are never consulted.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = re.compile(r"\.(champsimtrace|champsim|trace)\.(xz|gz)$")
MIN_MPKI = 0.1


def stem(path):
    return EXT.sub("", path).replace("/", "_")


def load_mpki(run_dirs):
    """LLC demand-load MPKI per trace stem, from ChampSim output files."""
    out = {}
    for d in run_dirs:
        for txt in Path(d).glob("*.txt"):
            text = txt.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"^== trace: (\S+)", text, re.M)
            done = re.search(r"Simulation complete CPU 0 instructions: (\d+)", text)
            ld = re.search(r"cpu0->LLC LOAD\s+ACCESS:\s+\d+ HIT:\s+\d+ MISS:\s+(\d+)", text)
            if m and done and ld:
                out[stem(m.group(1))] = 1000 * int(ld.group(1)) / int(done.group(1))
    return out


def main():
    mpki = load_mpki(sys.argv[1:])
    with open(ROOT / "configs" / "traces_study.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    final = []
    for suite in dict.fromkeys(r["suite"] for r in rows):
        study = [r for r in rows if r["suite"] == suite and r["role"] != "reserve"]
        reserves = [r for r in rows if r["suite"] == suite and r["role"] == "reserve"]
        for r in study:
            v = mpki.get(stem(r["path"]))
            if v is not None and v >= MIN_MPKI:
                final.append({**r, "status": "original", "replaces": "", "llc_load_mpki": f"{v:.3f}"})
                continue
            why = "no simulation result" if v is None else f"MPKI {v:.3f} < {MIN_MPKI}"
            chosen = None
            while reserves and chosen is None:
                c = reserves.pop(0)
                cv = mpki.get(stem(c["path"]))
                if cv is None:
                    print(f"{suite}: reserve {c['application']} has no simulation result, skipped")
                elif cv < MIN_MPKI:
                    print(f"{suite}: reserve {c['application']} skipped (MPKI {cv:.3f} < {MIN_MPKI})")
                else:
                    chosen = (c, cv)
            if chosen:
                c, cv = chosen
                print(f"{suite} {r['role']}: {r['application']} ({why}) -> replaced by {c['application']} (MPKI {cv:.3f})")
                final.append({**c, "role": r["role"], "order": r["order"], "status": "replacement",
                              "replaces": r["application"], "llc_load_mpki": f"{cv:.3f}"})
            else:
                print(f"{suite} {r['role']}: {r['application']} ({why}) -> dropped, no reserve left")
    with open(ROOT / "configs" / "traces_final.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(final[0]))
        w.writeheader()
        w.writerows(final)
    for suite in dict.fromkeys(r["suite"] for r in final):
        s = [r for r in final if r["suite"] == suite]
        print(f"{suite:10s} final: {len(s)} traces ({sum(r['role'] == 'train' for r in s)} train, "
              f"{sum(r['role'] == 'heldout' for r in s)} heldout)")


if __name__ == "__main__":
    main()
