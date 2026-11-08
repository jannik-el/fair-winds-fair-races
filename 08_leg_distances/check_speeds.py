"""Sanity check of the leg distances: the speed they imply for each leg's fleet, and why a speed
is off.

Speed = distance / median real elapsed time of the leg's finishers (not scored at the time
limit, not flagged for review). The distance is the official one where official_distances.csv
has it, otherwise the modelled race distance. Tall ships average roughly 4-7 kn, and above
10 kn over a whole race is unlikely, so a leg far outside that is flagged with the reason:

  finished early   the note in legs.csv says the race finished at sea before the port, so
                   the modelled distance is too long (too fast)
  stopped race     all real times within 5 % of each other: the race was stopped, the times
                   are the time until then, not a sailed distance (too fast)
  few real times   fewer than MIN_REAL ships, or under MIN_REAL_SHARE of the finishers, have a
                   real time; the rest were scored at the time limit, so only the fastest ships
                   are timed and the median is biased fast
  long course      the note says the course went round waypoints, longer than the direct
                   route (too slow)

Writes plots/speeds.png and speed_check.csv, and prints the legs outside SLOW..FAST.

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
SLOW, FAST, UNLIKELY = 3.0, 8.0, 10.0  # knots
MIN_REAL, MIN_REAL_SHARE = 5, 1 / 3
STOPPED_SPREAD = 1.05
EARLY_WORDS = ("finished off", "finished in", "finish line reportedly", "stopped at sea", "race finished")
LONG_WORDS = ("waypoints", "round waypoints")
COLOURS = {"": "#2a78d6", "finished early": "#eb6834", "stopped race": "#eb6834",
           "few real times": "#eda100", "long course": "#1baf7a"}


def main() -> None:
    legs = {int(r["race_id"]): r for r in csv.DictReader((HERE / "leg_distances.csv").open(encoding="utf-8"))}
    notes = {int(r["race_id"]): r["note"] for r in csv.DictReader((HERE / "legs.csv").open(encoding="utf-8"))}
    official = {int(r["race_id"]): float(r["official_nm"])
                for r in csv.DictReader((HERE / "official_distances.csv").open(encoding="utf-8"))
                if r["kind"] != "secondary"}
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = []
    for race_id, leg in legs.items():
        if not leg.get("race_nm"):
            continue
        hours = [e / 3600 for (e,) in con.execute("""
            SELECT elapsed_s FROM race_entry WHERE race_id = ? AND status = 'finished'
              AND finished_at_time_limit = 0 AND needs_review = 0 AND elapsed_s > 0""", (race_id,))]
        if not hours:
            continue
        finishers, at_limit = con.execute("""
            SELECT SUM(status = 'finished'), SUM(status = 'finished' AND finished_at_time_limit = 1)
            FROM race_entry WHERE race_id = ?""", (race_id,)).fetchone()
        nm = official.get(race_id, float(leg["race_nm"]))
        kn = nm / float(np.median(hours))
        note = notes.get(race_id, "").lower()
        reasons = []
        if race_id not in official and any(w in note for w in EARLY_WORDS):
            reasons.append("stopped race" if "stopped" in note else "finished early")
        if len(hours) >= 5 and max(hours) / min(hours) < STOPPED_SPREAD:
            reasons.append("stopped race")
        if len(hours) < MIN_REAL or len(hours) < MIN_REAL_SHARE * finishers:
            reasons.append("few real times")
        if race_id not in official and any(w in note for w in LONG_WORDS):
            reasons.append("long course")
        rows.append({"race_id": race_id, "leg": f"{leg['year']} {leg['start_port']} → {leg['finish_port']}",
                     "distance_nm": round(nm), "distance_from": "official" if race_id in official else "model",
                     "real_times": len(hours), "finishers": finishers, "at_time_limit": at_limit or 0,
                     "median_h": round(float(np.median(hours)), 1), "speed_kn": round(kn, 1),
                     "fastest_kn": round(nm / min(hours), 1), "reason": ", ".join(dict.fromkeys(reasons))})
    con.close()
    rows.sort(key=lambda r: r["speed_kn"])

    print(f"median speed over {len(rows)} legs: {np.median([r['speed_kn'] for r in rows]):.1f} kn "
          f"(official distance used for {sum(r['distance_from'] == 'official' for r in rows)})")
    print(f"{'kn':>5}  {'leg':<34}{'nm':>5} {'from':<9}{'real/fin':>9}{'limit':>6}  reason")
    for r in rows:
        if not SLOW <= r["speed_kn"] <= FAST:
            print(f"{r['speed_kn']:5.1f}  {r['leg']:<34}{r['distance_nm']:>5} {r['distance_from']:<9}"
                  f"{r['real_times']:>4}/{r['finishers']:<4}{r['at_time_limit']:>6}  {r['reason'] or '?'}")
    with (HERE / "speed_check.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    fig, ax = plt.subplots(figsize=(8, 0.18 * len(rows) + 1.6))
    y = np.arange(len(rows))
    ax.axvspan(SLOW, FAST, color="#e6e5e1", zorder=0)
    ax.axvline(UNLIKELY, color="#8a8984", lw=0.8, ls="--")
    for yi, r in zip(y, rows):
        reason = r["reason"].split(", ")[0]
        ax.barh(yi, r["speed_kn"], color=COLOURS.get(reason, "#2a78d6"), zorder=2)
        if r["reason"]:
            ax.text(r["speed_kn"] + 0.15, yi, r["reason"], va="center", fontsize=5.5, color="#52514e")
    ax.set_yticks(y, [r["leg"] + (" *" if r["distance_from"] == "official" else "") for r in rows], fontsize=6)
    ax.set_xlabel("median speed of the leg's finishers (kn) = distance / median real elapsed time")
    from matplotlib.patches import Patch
    shown = {}
    for reason, colour in COLOURS.items():
        shown.setdefault(colour, []).append(reason or "no reason found")
    ax.legend(handles=[Patch(color=c, label=" / ".join(n)) for c, n in shown.items()], loc="lower right", fontsize=7)
    ax.set_title(f"Implied fleet speed per leg. Grey: {SLOW:.0f}-{FAST:.0f} kn, dashed: {UNLIKELY:.0f} kn. "
                 "* official distance", fontsize=9)
    fig.tight_layout()
    (HERE / "plots").mkdir(exist_ok=True)
    fig.savefig(HERE / "plots" / "speeds.png", dpi=110)
    print("wrote plots/speeds.png and speed_check.csv")


if __name__ == "__main__":
    main()
