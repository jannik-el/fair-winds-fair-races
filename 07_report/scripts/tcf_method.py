"""Derive one TCF per ship and event, and plot their distribution (Methods).

STI applies the TCF as corrected = elapsed x TCF (rule 20.2), so on a clean finish the factor
corrected / elapsed is the ship's TCF. A finish is clean when it is on a race leg, has both
times, and none of these hold (the cleaning described in the Data section):

  - scored at the time limit (flagged in the PDF): its corrected time is a distance-based score
    (rule 20.3), not elapsed x TCF;
  - an unflagged time limit: an elapsed time of a whole number of hours shared by two or more
    ships of the leg;
  - a stopped race: five or more ships within 5 % of each other on elapsed time;
  - a rescored race: five or more finishes, whose median corrected / elapsed is above 1.5, so its corrected times
    are not elapsed x TCF at all (Garibaldi 2010: every ship finished on one day, factors 1.2-2.4);
  - flagged for review (OCR rows whose times did not parse cleanly).

A ship sails all races of an event on one rating certificate (rule 2), so its event TCF is the
printed TCF where there is one, and otherwise its lowest clean factor in that event: penalties
and redress only add time, so the lowest factor is the one without extras. Per event rather than
per year, because a year can hold several events. A ship-event's class is the class the ship
raced in most often in that event.

Writes 07_report/generated/tcf_method.svg (the event TCFs, printed or computed),
tcf_class.svg (kernel densities per class) and tcf_method.typ.

    uv run python 07_report/scripts/tcf_method.py
"""

from __future__ import annotations

import logging
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import gaussian_kde  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "__data_store" / "__database" / "tallships.db"
OUT = ROOT / "07_report" / "generated"

TOL = 0.005  # two factors within 0.5 % count as the same (minute rounding moves it < 0.1 %)
STOPPED_RATIO = 1.05
STOPPED_MIN = 5
RESCORED = 1.5  # real TCFs are 0.45-1.3; normal legs have a median factor of at most ~1.1
PLAUSIBLE = (0.3, 2.0)  # a factor outside this is a parse error, not a rating

INK, INK_2, GRID, AXIS = "#0b0b0b", "#52514e", "#e6e5e1", "#8a8984"
FONT = "New Computer Modern"
PRINTED, COMPUTED = "#0b4f9c", "#2a78d6"
CLASSES = {"A": "#2a78d6", "B": "#eb6834", "C": "#1baf7a", "D": "#eda100"}


def style(ax) -> None:
    ax.tick_params(colors=INK_2, length=2, labelsize=6.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.6)


def load_finishes(con: sqlite3.Connection) -> list[dict]:
    """Every finish on a race leg, with its factor and whether it is clean (see the docstring)."""
    rows = [dict(zip(("race", "vessel", "event", "cls", "elapsed", "corrected", "rating", "limit",
                      "review", "entry"), r)) for r in con.execute("""
        SELECT e.race_id, e.vessel_id, r.event_id, e.class, e.elapsed_s, e.corrected_s, e.rating,
               e.finished_at_time_limit, e.needs_review, e.entry_id
        FROM race_entry e JOIN race r USING (race_id) JOIN event ev USING (event_id)
        WHERE r.kind = 'leg' AND e.status = 'finished'
    """)]

    # unflagged time limits and stopped races, per leg
    by_race: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        by_race[r["race"]].append(r)
    for leg in by_race.values():
        whole = Counter(r["elapsed"] for r in leg if r["elapsed"] and r["elapsed"] % 3600 == 0)
        sailed = [r["elapsed"] for r in leg if r["elapsed"] and not r["limit"]]
        stopped = len(sailed) >= STOPPED_MIN and max(sailed) / min(sailed) < STOPPED_RATIO
        factors = [r["corrected"] / r["elapsed"] for r in leg
                   if r["elapsed"] and r["corrected"] and not r["limit"]]
        rescored = len(factors) >= STOPPED_MIN and float(np.median(factors)) > RESCORED
        for r in leg:
            r["unflagged"] = bool(r["elapsed"] and not r["limit"] and whole[r["elapsed"]] >= 2)
            r["stopped"] = stopped
            r["rescored"] = rescored

    for r in rows:
        r["factor"] = r["corrected"] / r["elapsed"] if r["elapsed"] and r["corrected"] else None
        r["clean"] = (not (r["limit"] or r["unflagged"] or r["stopped"] or r["rescored"]
                            or r["review"])
                      and r["factor"] is not None and PLAUSIBLE[0] < r["factor"] < PLAUSIBLE[1])
    return rows


def event_tcfs(rows: list[dict]) -> tuple[dict, dict, dict, dict]:
    """One TCF per (vessel, event): printed if any, else the lowest clean factor in that event.

    Returns (event_tcf, printed, clean_by_event, classes), the last a Counter of the classes the
    ship raced in per (vessel, event)."""
    clean_by_event: dict[tuple, list[float]] = defaultdict(list)
    printed: dict[tuple, float] = {}
    classes: dict[tuple, Counter] = defaultdict(Counter)
    for r in rows:
        key = (r["vessel"], r["event"])
        if r["clean"]:
            clean_by_event[key].append(r["factor"])
        if r["rating"]:
            printed[key] = r["rating"]
        if r["cls"]:
            classes[key][r["cls"]] += 1
    event_tcf = {k: min(v) for k, v in clean_by_event.items()} | printed
    return event_tcf, printed, clean_by_event, classes


def main() -> None:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = load_finishes(con)
    names = dict(con.execute("SELECT vessel_id, name FROM vessel"))
    years = dict(con.execute("SELECT event_id, year FROM event"))
    con.close()
    event_tcf, printed, clean_by_event, classes = event_tcfs(rows)
    computed = [v for k, v in event_tcf.items() if k not in printed]
    lowest = min(event_tcf, key=event_tcf.get)
    highest = max(event_tcf, key=event_tcf.get)

    # checks: derived against printed, and one factor per ship-event
    both = [(r["factor"], r["rating"]) for r in rows if r["rating"] and r["clean"]]
    multi = [v for v in clean_by_event.values() if len(v) >= 2]
    n_one = sum(all(f / min(v) - 1 < TOL for f in v) for v in multi)

    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "seal-team", "font.family": FONT,
                         "font.size": 8})
    OUT.mkdir(parents=True, exist_ok=True)

    # ---- the event TCFs, stacked by printed or computed ----
    bins = np.arange(0.3, 1.45, 0.025)
    fig, ax = plt.subplots(figsize=(3.3, 1.8))
    ax.hist([list(printed.values()), np.clip(computed, bins[0], bins[-1] - 1e-6)], bins=bins,
            stacked=True, color=[PRINTED, COMPUTED],
            label=[f"printed (n={len(printed)})", f"computed (n={len(computed)})"],
            edgecolor="white", linewidth=0.4, zorder=2)
    # kernel density of all event TCFs, scaled to ship-events per bin
    all_tcf = np.array(list(event_tcf.values()))
    xs = np.linspace(bins[0], bins[-1], 500)
    ax.plot(xs, gaussian_kde(all_tcf)(xs) * len(all_tcf) * (bins[1] - bins[0]), color=INK,
            lw=1.0, zorder=3, label="density")
    mean = float(all_tcf.mean())
    ax.axvline(mean, color=INK, lw=0.8, ls="--", zorder=3)
    ax.set_xlim(bins[0], bins[-1])
    ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
    ax.annotate(f"mean {mean:.2f}", (mean, ax.get_ylim()[1]), xytext=(3, -1),
                textcoords="offset points", ha="left", va="top", fontsize=6, color=INK, zorder=4)
    ax.set_xlabel("TCF (one per ship and event)", color=INK_2, fontsize=7)
    ax.set_ylabel("ship-events", color=INK_2, fontsize=7)
    ax.yaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    ax.legend(loc="upper right", frameon=False, fontsize=6.5, handlelength=0.9, handletextpad=0.4,
              labelcolor=INK)
    # name the lowest and highest TCF; a value off the axis points at the edge bin it is drawn in
    for key, text_x, ha, text_y in ((lowest, bins[0] + 0.01, "left", 31),
                                    (highest, bins[-1] - 0.01, "right", 22)):
        value = event_tcf[key]
        x = min(max(value, bins[0]), bins[-1] - 0.0125)
        ax.annotate(f"{names[key[0]]}\n{years[key[1]]}, {value:.2f}", (x, 1.5),
                    xytext=(text_x, text_y), ha=ha, va="bottom", fontsize=6, color=INK, zorder=4,
                    arrowprops={"arrowstyle": "-", "color": INK_2, "lw": 0.5,
                                "shrinkA": 1, "shrinkB": 1})
    fig.savefig(OUT / "tcf_method.svg", bbox_inches="tight", pad_inches=0.02, transparent=True,
                metadata={"Date": None})
    plt.close(fig)

    # ---- one kernel density per class, its median dashed, the class named at its peak ----
    by_class = {c: np.array([v for k, v in event_tcf.items()
                             if classes[k] and classes[k].most_common(1)[0][0] == c]) for c in CLASSES}
    fig, ax = plt.subplots(figsize=(3.3, 1.9))
    x = np.linspace(0.4, 1.3, 500)
    for cls, values in by_class.items():
        y = gaussian_kde(values)(x)
        ax.fill_between(x, y, color=CLASSES[cls], alpha=0.12, lw=0, zorder=2)
        ax.plot(x, y, color=CLASSES[cls], lw=1.2, zorder=3)
        median = float(np.median(values))
        ax.plot([median, median], [0, np.interp(median, x, y)], color=CLASSES[cls], lw=0.8, ls="--",
                zorder=3)
        # B's peak is left of A's, so B is labelled on its left
        peak = int(np.argmax(y))
        left = cls == "B"
        ax.annotate(f"Class {cls}", (x[peak], y[peak]), xytext=(-5 if left else 5, 0),
                    textcoords="offset points", ha="right" if left else "left", va="center",
                    fontsize=6.5, color=INK, zorder=4)
    ax.set_xlim(x[0], x[-1])
    ax.set_ylim(0, None)
    ax.margins(y=0.15)
    ax.set_xlabel("TCF (one per ship and event)", color=INK_2, fontsize=7)
    ax.set_ylabel("density", color=INK_2, fontsize=7)
    ax.set_yticks([])
    style(ax)
    ax.spines["left"].set_visible(False)
    fig.savefig(OUT / "tcf_class.svg", bbox_inches="tight", pad_inches=0.02, transparent=True,
                metadata={"Date": None})

    values = np.array(list(event_tcf.values()))
    stats = {
        "n-finished": len(rows),
        "n-clean": sum(r["clean"] for r in rows),
        "n-limit-flagged": sum(bool(r["limit"]) for r in rows),
        "n-limit-unflagged": sum(r["unflagged"] for r in rows),
        "n-stopped": sum(r["stopped"] for r in rows),
        "n-rescored": sum(r["rescored"] for r in rows),
        "n-review": sum(bool(r["review"]) for r in rows),
        "n-printed": sum(bool(r["rating"]) for r in rows),
        "n-events": len(event_tcf),
        "n-events-printed": len(printed),
        "n-events-computed": len(computed),
        "n-computed-out": sum(not bins[0] <= v < bins[-1] for v in computed),
        "n-both": len(both),
        "n-both-agree": sum(abs(f / p - 1) < TOL for f, p in both),
        "n-events-multi": len(multi),
        "n-events-one": n_one,
        "tol-pct": 100 * TOL,
        "median": f"{np.median(values):.2f}",
        "mean": f"{values.mean():.2f}",
        "n-over-1-3": int((values > 1.3).sum()),
        "lowest": f'"{names[lowest[0]]}"', "lowest-year": years[lowest[1]],
        "lowest-tcf": f"{event_tcf[lowest]:.2f}",
        "highest": f'"{names[highest[0]]}"', "highest-year": years[highest[1]],
        "highest-tcf": f"{event_tcf[highest]:.2f}",
    }
    lines = [f"  {k}: {v},\n" for k, v in stats.items()]
    lines.append("  class-median: (" + ", ".join(f"{c}: {np.median(v):.2f}" for c, v in by_class.items())
                 + "),\n")
    lines.append("  class-n: (" + ", ".join(f"{c}: {len(v)}" for c, v in by_class.items()) + "),\n")
    (OUT / "tcf_method.typ").write_text(
        "// Generated by 07_report/scripts/tcf_method.py. Do not edit by hand.\n\n"
        "#let tcf-method = (\n" + "".join(lines) + ")\n", encoding="utf-8")
    print(f"wrote generated/tcf_method.svg, tcf_class.svg: {stats}")


if __name__ == "__main__":
    main()
