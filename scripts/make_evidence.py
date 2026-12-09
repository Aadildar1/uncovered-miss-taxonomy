"""Render selected lines of a log file as a clean terminal-style image.

The image is drawn from the real saved log text, so it can be traced back to
the file in logs/. It is not a screen capture.

Usage:
    python scripts/make_evidence.py LOG OUT.png --title "..." [--grep REGEX]
                                    [--head N] [--tail N] [--max-width 110]
"""
import argparse
import re
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BG, FG, DIM, BAR = "#1e1e2e", "#e6e6e6", "#9aa0b4", "#2d2d44"


def pick_lines(text, grep, head, tail):
    lines = text.splitlines()
    if grep:
        rx = re.compile(grep)
        lines = [ln for ln in lines if rx.search(ln)]
    if head and tail and len(lines) > head + tail:
        lines = lines[:head] + ["   ..."] + lines[-tail:]
    elif head:
        lines = lines[:head]
    elif tail:
        lines = lines[-tail:]
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    ap.add_argument("--grep")
    ap.add_argument("--head", type=int, default=0)
    ap.add_argument("--tail", type=int, default=0)
    ap.add_argument("--max-width", type=int, default=110)
    args = ap.parse_args()

    text = Path(args.log).read_text(encoding="utf-8", errors="replace")
    lines = []
    for ln in pick_lines(text, args.grep, args.head, args.tail):
        lines.extend(textwrap.wrap(ln, args.max_width, subsequent_indent="    ") or [""])

    width = max([len(ln) for ln in lines] + [len(args.title), 60])
    fig_w = width * 0.105 + 0.6
    fig_h = (len(lines) + 3) * 0.24 + 0.4
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=200, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(BG)
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, len(lines) + 3)

    top = len(lines) + 3
    ax.add_patch(plt.Rectangle((0, top - 1.5), 1, 1.5, color=BAR, zorder=0))
    ax.text(0.012, top - 0.75, args.title, color=FG, family="monospace",
            fontsize=10, fontweight="bold", va="center")
    ax.text(0.988, top - 0.75, Path(args.log).as_posix(), color=DIM,
            family="monospace", fontsize=8, va="center", ha="right")
    for i, ln in enumerate(lines):
        ax.text(0.012, top - 2.3 - i, ln, color=FG, family="monospace",
                fontsize=9, va="center")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, facecolor=BG)
    print(f"wrote {args.out} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
