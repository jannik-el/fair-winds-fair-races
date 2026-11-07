"""Sanity check of the leg distances: the speed they imply for each leg's fleet.

Speed = race distance / median real elapsed time of the leg's finishers (not scored at the time
limit, not flagged for review). Tall ships average roughly 4-7 kn, so a leg far outside that
has a distance that does not fit how the race was sailed: a race that finished at sea before
the port (too fast), or a short hop sailed over a longer course (too slow). Writes
plots/speeds.png and prints the legs outside SLOW..FAST.

    uv run --project 08_leg_distances python 08_leg_distances/check_speeds.py
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
DB = HERE.parent / "__data_store" / "__database" / "tallships.db"
SLOW, FAST = 3.0, 8.0  # knots


def main() -> None:
    legs = {int(r["race_id"]): r for r in csv.DictReader((HERE / "leg_distances.csv").open(encoding="utf-8"))}
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    hours: dict[int, list[float]] = {}
    for race_id, elapsed in con.execute("""
        SELECT race_id, elapsed_s FROM race_entry
        WHERE status = 'finished' AND finished_at_time_limit = 0 AND needs_review = 0 AND elapsed_s > 0
    """):
        hours.setdefault(race_id, []).append(elapsed / 3600)
    con.close()

    rows = []
    for race_id, leg in legs.items():
        if leg.get("race_nm") and race_id in hours:
            kn = float(leg["race_nm"]) / float(np.median(hours[race_id]))
            rows.append((kn, f"{leg['year']} {leg['start_port']} → {leg['finish_port']}", leg))
    rows.sort(key=lambda r: r[0])

    print(f"median speed over {len(rows)} legs: {np.median([r[0] for r in rows]):.1f} kn")
    for kn, label, leg in rows:
        if not SLOW <= kn <= FAST:
            print(f"  {kn:5.1f} kn  {label:<32} {leg['race_nm']:>5} nm  {leg['note'][:90]}")

    fig, ax = plt.subplots(figsize=(7, 0.18 * len(rows) + 1))
    y = np.arange(len(rows))
    colours = ["#eb6834" if not SLOW <= kn <= FAST else "#2a78d6" for kn, *_ in rows]
    ax.barh(y, [kn for kn, *_ in rows], color=colours)
    ax.set_yticks(y, [label for _, label, _ in rows], fontsize=6)
    ax.axvspan(SLOW, FAST, color="#e6e5e1", zorder=0)
    ax.set_xlabel("median speed of the leg's finishers (kn) = race distance / median elapsed time")
    ax.set_title(f"orange: outside {SLOW:.0f}-{FAST:.0f} kn", fontsize=9)
    fig.tight_layout()
    (HERE / "plots").mkdir(exist_ok=True)
    fig.savefig(HERE / "plots" / "speeds.png", dpi=110)
    print("wrote plots/speeds.png")


if __name__ == "__main__":
    main()
