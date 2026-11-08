"""Compare the modelled race distances with official ones (official_distances.csv).

The official distances come from STI documents (sailing instructions, advance notices, facts
and figures: kind = primary, or computed from the published course coordinates: coordinates)
and, as a weaker check, news reports (secondary). Two ways of running the model:

  from ports      how every leg is estimated: start and finish lines found from the ports
  official areas  the start and finish areas STI published, where given, used as the lines
                  themselves; this isolates the routing and mark step from the guess of where
                  the race starts and ends

and a sensitivity check of the two clearances (start/finish lines OFFSHORE_NM off land,
course legs MARK_CLEARANCE_NM off land) in the from-ports mode.

Writes plots/official_vs_model.png (scatter) and official_comparison.csv; the outliers are
drawn as maps by plot_official_course.py --outliers. The sensitivity check (slow) runs with --sensitivity.

    uv run --project 08_leg_distances python 08_leg_distances/compare_official.py [--sensitivity]
"""

from __future__ import annotations

import csv
import itertools
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import route as R  # noqa: E402

HERE = R.HERE
DEFAULTS = (R.OFFSHORE_NM, R.MARK_CLEARANCE_NM)  # as set in route.py
OFFSHORE_GRID = [5, 10]
MARK_GRID = [2, 5, 10]


def run(leg, off, use_areas=False):
    lat1, lon1, lat2, lon2 = (float(leg[k]) for k in ("start_lat", "start_lon", "finish_lat", "finish_lon"))
    fs = ff = False
    if use_areas:
        if off["start_lat"]:
            lat1, lon1, fs = float(off["start_lat"]), float(off["start_lon"]), True
        if off["finish_lat"]:
            lat2, lon2, ff = float(off["finish_lat"]), float(off["finish_lon"]), True
    nm, info = R.route(lat1, lon1, lat2, lon2, fixed_start=fs, fixed_finish=ff)
    return nm, info["n_marks"]


def main() -> None:
    legs = {r["race_id"]: r for r in csv.DictReader(R.LEGS.open(encoding="utf-8"))}
    official = list(csv.DictReader((HERE / "official_distances.csv").open(encoding="utf-8")))

    # sensitivity, from ports
    sens = {}
    grid = itertools.product(OFFSHORE_GRID, MARK_GRID) if "--sensitivity" in sys.argv else []
    for o, m in grid:
        R.OFFSHORE_NM, R.MARK_CLEARANCE_NM = o, m
        sens[(o, m)] = {off["race_id"]: run(legs[off["race_id"]], off)[0] for off in official}
    R.OFFSHORE_NM, R.MARK_CLEARANCE_NM = DEFAULTS

    rows = []
    for off in official:
        leg = legs[off["race_id"]]
        ports_nm, ports_marks = run(leg, off)
        areas_nm, areas_marks = run(leg, off, use_areas=True)
        has_area = bool(off["start_lat"] or off["finish_lat"])
        rows.append({"race_id": off["race_id"], "year": off["year"], "race": off["race"], "kind": off["kind"],
                     "official_nm": float(off["official_nm"]), "model_ports_nm": round(ports_nm),
                     "marks_ports": ports_marks,
                     "model_areas_nm": round(areas_nm) if has_area else "",
                     "marks_areas": areas_marks if has_area else ""})

    def err(model, rows_):
        e = np.array([100 * (r[model] / r["official_nm"] - 1) for r in rows_ if r[model] != ""])
        return e

    primary = [r for r in rows if r["kind"] != "secondary"]
    print(f"{'race':<34}{'official':>9}{'ports':>7}{'marks':>6}{'areas':>7}{'marks':>6}   kind")
    for r in rows:
        print(f"{r['year']} {r['race']:<29}{r['official_nm']:>9.0f}{r['model_ports_nm']:>7}{r['marks_ports']:>6}"
              f"{str(r['model_areas_nm']):>7}{str(r['marks_areas']):>6}   {r['kind']}")
    for name, key in (("from ports", "model_ports_nm"), ("official areas", "model_areas_nm")):
        e = err(key, primary)
        print(f"{name:>15}: {len(e)} primary legs, median error {np.median(e):+.0f}%, "
              f"median |error| {np.median(np.abs(e)):.0f}%, worst {e[np.argmax(np.abs(e))]:+.0f}%")
    if sens:
        print("sensitivity (from ports, primary legs): median |error|")
    for (o, m), d in sens.items():
        e = np.array([100 * (d[r["race_id"]] / r["official_nm"] - 1) for r in primary])
        print(f"  lines {o:>2} nm off, legs {m:>2} nm off land: median {np.median(e):+.0f}%, "
              f"median |error| {np.median(np.abs(e)):.0f}%")

    with (HERE / "official_comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # plot: official against model, both modes, with the 1:1 line and ±20 %
    fig, ax = plt.subplots(figsize=(9.5, 7))
    hi = max(max(r["official_nm"], r["model_ports_nm"]) for r in rows) * 1.1
    x = np.array([10, hi])
    ax.plot(x, x, color="#0b0b0b", lw=0.8)
    ax.fill_between(x, 0.8 * x, 1.2 * x, color="#e6e5e1", zorder=0, label="±20 %")
    for r in rows:
        mk = "o" if r["kind"] != "secondary" else "D"
        ax.plot(r["official_nm"], r["model_ports_nm"], mk, color="#2a78d6", mfc="#2a78d6" if r["kind"] != "secondary" else "white", ms=7)
        if r["model_areas_nm"] != "":
            ax.plot(r["official_nm"], r["model_areas_nm"], mk, color="#eb6834", ms=7)
            ax.plot([r["official_nm"]] * 2, [r["model_ports_nm"], r["model_areas_nm"]], color="#8a8984", lw=0.6)
    ax.plot([], [], "o", color="#2a78d6", label="model from ports (STI document)")
    ax.plot([], [], "D", color="#2a78d6", mfc="white", label="model from ports (news report)")
    ax.plot([], [], "o", color="#eb6834", label="model from the official start/finish areas")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(80, hi)
    ax.set_ylim(80, hi)
    ax.set_xlabel("official course distance (nm)")
    ax.set_ylabel("modelled race distance (nm)")
    ax.legend(loc="upper left", fontsize=8)
    # labels in a column right of the plot, in the order of the points' heights, each with a
    # leader line to its point (labels next to the points overlap in the 270-400 nm cluster)
    lab = sorted(rows, key=lambda r: r["model_ports_nm"])
    for k, r in enumerate(lab):
        ax.annotate(f"{r['year']} {r['race']}", xy=(r["official_nm"], r["model_ports_nm"]), xycoords="data",
                    xytext=(1.03, (k + 0.5) / len(lab)), textcoords="axes fraction", fontsize=7,
                    va="center", ha="left", annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color="#b5b3ad", lw=0.5, shrinkA=0, shrinkB=4))
    ax.set_title(f"Modelled vs official race distances (lines {R.OFFSHORE_NM} nm off, "
                 f"legs {R.MARK_CLEARANCE_NM} nm off land)", fontsize=10)
    fig.tight_layout()
    fig.savefig(HERE / "plots" / "official_vs_model.png", dpi=120)
    plt.close(fig)

    print("wrote official_comparison.csv and plots/official_vs_model.png")


if __name__ == "__main__":
    main()
