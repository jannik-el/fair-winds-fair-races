"""Write the histogram of race durations (fig-elapsed): one value per race leg.

The elapsed time is the uncorrected time a ship actually took to sail a leg. Only
real ones are used: finishers on race legs, not scored at the time limit (their
"elapsed" time is the limit, not a sailed time), and not flagged for review. Each leg
is then summarised by the median real elapsed time of its finishers, so every leg
counts once and big fleets do not dominate the shape. Legs with fewer than
MIN_FINISHERS real times are left out (the 2023 sprint ranking has a single one).

Where part of a fleet was scored at the time limit, only the faster ships have real
times, so that leg's median is on the short side.

A kernel density estimate (Gaussian, Scott's bandwidth), reflected at zero so no
density leaks below it, is drawn over the histogram, scaled to legs per bin.
Everything comes from tallships.db. Writes 07_report/generated/elapsed_distribution.svg
and elapsed_distribution.typ (numbers for the text).

    uv run python 07_report/scripts/elapsed_distribution.py
"""

from __future__ import annotations

import logging
import sqlite3
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import gaussian_kde  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "__data_store" / "__database" / "tallships.db"
OUT = ROOT / "07_report" / "generated"

BAR = "#2a78d6"
INK, INK_2, GRID, AXIS = "#0b0b0b", "#52514e", "#e6e5e1", "#8a8984"
FONT = "New Computer Modern"
BIN_DAYS = 1.0
MIN_FINISHERS = 2


def main() -> None:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute("""
        SELECT r.race_id, e.elapsed_s / 86400.0, v.name, ev.year, ev.name, r.name
        FROM race_entry e JOIN race r USING (race_id) JOIN event ev USING (event_id)
             JOIN vessel v USING (vessel_id)
        WHERE r.kind = 'leg' AND e.status = 'finished' AND e.elapsed_s > 0
          AND e.finished_at_time_limit = 0 AND e.needs_review = 0
    """).fetchall()
    n_limit = con.execute("""
        SELECT COUNT(*) FROM race_entry e JOIN race r USING (race_id)
        WHERE r.kind = 'leg' AND e.status = 'finished' AND e.finished_at_time_limit = 1
    """).fetchone()[0]
    n_legs_all = con.execute("SELECT COUNT(*) FROM race WHERE kind = 'leg'").fetchone()[0]
    con.close()

    times: dict[int, list[float]] = defaultdict(list)
    info: dict[int, tuple[int, str, str]] = {}
    for race_id, d, _, year, event, race in rows:
        times[race_id].append(d)
        info[race_id] = (year, event, race)
    legs = {r: float(np.median(t)) for r, t in times.items() if len(t) >= MIN_FINISHERS}
    days = np.array(list(legs.values()))
    median = float(np.median(days))
    longest = max(legs, key=legs.get)
    bins = np.arange(0, days.max() + BIN_DAYS, BIN_DAYS)

    # a fixed hashsalt and no date keep the SVG byte-identical when the plot has not changed
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "seal-team", "font.family": FONT,
                         "font.size": 8})
    fig, ax = plt.subplots(figsize=(3.3, 2.0))
    ax.hist(days, bins=bins, color=BAR, edgecolor="white", linewidth=0.4, alpha=0.55, zorder=2)

    # density on the day scale, reflected at zero so no mass falls below it; times n * bin width
    # puts it on the scale of the bars
    kde = gaussian_kde(days)
    x = np.linspace(0, bins[-1], 600)
    ax.plot(x, (kde(x) + kde(-x)) * len(days) * BIN_DAYS, color=BAR, lw=1.3, zorder=3)

    # the longest leg. One text per line, each right-aligned at the same x: Typst sets the text in
    # another font than matplotlib measured, so matplotlib's own multi-line layout would be ragged
    year, event, race = info[longest]
    event = event.removesuffix(f" {year}")
    leg = race.split(" - ", 1)[-1].replace(" to ", "–")
    d = legs[longest]
    ax.annotate("", (d, 1), xytext=(0, 26), textcoords="offset points",
                arrowprops=dict(arrowstyle="-", color=INK_2, lw=0.5, shrinkA=0, shrinkB=1), zorder=4)
    lines = [f"{year} {event}", f"{leg}, {d:.1f} days"]
    for i, line in enumerate(reversed(lines)):
        ax.annotate(line, (d, 1), xytext=(-2, 28 + 8 * i), textcoords="offset points", ha="right",
                    va="bottom", fontsize=6, color=INK, zorder=4)

    ax.axvline(median, color=INK, lw=0.8, ls="--", zorder=3)
    ax.text(median + 0.2, 1.0, f"median {median:.1f} days", transform=ax.get_xaxis_transform(),
            ha="left", va="top", fontsize=6.5, color=INK)

    ax.set_xlim(0, bins[-1])
    ax.set_xticks(range(0, int(bins[-1]) + 1, 2))
    ax.set_xlabel("median elapsed time of the leg (days)", color=INK_2, fontsize=7)
    ax.set_ylabel("race legs", color=INK_2, fontsize=7)
    ax.yaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    ax.tick_params(colors=INK_2, length=2, labelsize=6.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.6)

    # the longest single time a ship sailed, for the text
    record = max(rows, key=lambda r: r[1])
    n_entries = sum(len(times[r]) for r in legs)

    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "elapsed_distribution.svg", bbox_inches="tight", pad_inches=0.02, transparent=True,
                metadata={"Date": None})
    (OUT / "elapsed_distribution.typ").write_text(
        "// Generated by 07_report/scripts/elapsed_distribution.py. Do not edit by hand.\n\n"
        f"#let elapsed = (n-legs: {len(legs)}, n-legs-all: {n_legs_all}, n-entries: {n_entries}, "
        f"n-time-limit: {n_limit}, min-finishers: {MIN_FINISHERS},\n"
        f"  median-days: {median:.1f}, p10-days: {np.quantile(days, 0.1):.1f}, "
        f"p90-days: {np.quantile(days, 0.9):.1f}, n-over-7-days: {(days > 7).sum()},\n"
        f"  longest-leg: \"{leg}\", longest-event: \"{year} {event}\", longest-days: {d:.1f},\n"
        f"  record-vessel: \"{record[2]}\", record-days: {record[1]:.1f})\n", encoding="utf-8")
    print(f"wrote generated/elapsed_distribution.svg: {len(legs)} legs ({n_entries} real times), "
          f"median {median:.2f} days, longest {leg} {d:.1f} days")


if __name__ == "__main__":
    main()
