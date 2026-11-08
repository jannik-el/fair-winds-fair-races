"""Draw what STI published for a race next to the course the algorithm sets (from the ports).

What STI published, as far as it is known: the full course (start, waypoints with the side they
are left on, finish) from official_courses.csv, otherwise the official start and finish areas
from official_distances.csv, otherwise only the official distance. The algorithm: start line,
marks and finish line from route.py.

    uv run --project 08_leg_distances python 08_leg_distances/plot_official_course.py [race_id ...]
    uv run --project 08_leg_distances python 08_leg_distances/plot_official_course.py --outliers [pct]

Without arguments: the 2024 races Mariehamn -> Szczecin (a close match) and Tallinn -> Turku.
--outliers draws every race of official_comparison.csv (run compare_official.py first) whose
modelled distance is off by more than pct % (default 20), to plots/official_outliers.png.
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

import route as R  # noqa: E402

DEFAULT = ["61", "60"]
LAND, SEA = "#a39d8c", "#d6e6f2"
BLUE, INK, ORANGE, GREY = "#2a78d6", "#0b0b0b", "#eb6834", "#8a8984"
NCOLS = 4


def panel(ax, rid, leg, official, course):
    lat1, lon1, lat2, lon2 = (float(leg[k]) for k in ("start_lat", "start_lon", "finish_lat", "finish_lon"))
    nm, info = R.route(lat1, lon1, lat2, lon2)
    g = info["grid"]
    pr, pc = info["grid_path"]
    off = official[rid]
    off_nm = float(off["official_nm"])

    # the algorithm: port approaches (dotted), course start line -> marks -> finish line
    tlat, tlon = info["track"]
    ax.plot(tlon, tlat, color=BLUE, lw=0.8, ls=":", zorder=3)
    rlat, rlon = g.latlon(pr[info["race_idx"]], pc[info["race_idx"]])
    ax.plot(rlon, rlat, color=BLUE, lw=2.2, zorder=4, label=f"algorithm: {nm:.0f} nm, {info['n_marks']} marks")
    ax.plot(rlon[1:-1], rlat[1:-1], "o", color=BLUE, ms=6, mec="white", zorder=5)
    ax.plot(rlon[0], rlat[0], "^", color=BLUE, ms=10, mec="white", zorder=5)
    ax.plot(rlon[-1], rlat[-1], "s", color=BLUE, ms=9, mec="white", zorder=5)

    # what STI published
    lat_pts, lon_pts = [], []
    if course.get(rid):
        pts = sorted(course[rid], key=lambda r: int(r["order"]))
        olat = np.array([float(p["lat"]) for p in pts])
        olon = np.array([float(p["lon"]) for p in pts])
        ax.plot(olon, olat, color=INK, lw=1.6, ls="--", zorder=4,
                label=f"official course: {off_nm:.0f} nm, {len(pts) - 2} waypoints")
        for p, la, lo in zip(pts, olat, olon):
            mk = {"start": "^", "finish": "s"}.get(p["point"], "D")
            ax.plot(lo, la, mk, color=INK, mfc=ORANGE if mk == "D" else INK, ms=8, mec="white", zorder=6)
            if p["point"].startswith("WP"):
                ax.annotate(f"{p['point']} ({p['rounding']})", (lo, la), xytext=(6, -10), textcoords="offset points",
                            fontsize=7, zorder=7, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
        lat_pts, lon_pts = list(olat), list(olon)
    else:
        known = False
        for key, mk in (("start", "^"), ("finish", "s")):
            if off[f"{key}_lat"]:
                la, lo = float(off[f"{key}_lat"]), float(off[f"{key}_lon"])
                ax.plot(lo, la, mk, color=INK, ms=9, mec="white", zorder=6)
                ax.annotate(f"official {key} area", (lo, la), xytext=(6, 6), textcoords="offset points", fontsize=7,
                            zorder=7, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
                lat_pts.append(la)
                lon_pts.append(lo)
                known = True
        label = f"official: {off_nm:.0f} nm" + ("" if known else " (no course published)")
        ax.plot([], [], color=INK, lw=1.6, ls="--", label=label)

    ax.plot([lon1, lon2], [lat1, lat2], "o", color=GREY, ms=6, zorder=5)
    ax.annotate(leg["start_port"], (lon1, lat1), xytext=(5, 5), textcoords="offset points", fontsize=8, color=INK)
    ax.annotate(leg["finish_port"], (lon2, lat2), xytext=(5, 5), textcoords="offset points", fontsize=8, color=INK)

    la_all = np.r_[tlat, lat_pts]
    lo_all = np.r_[tlon, lon_pts]
    pad = max(0.3, 0.1 * max(np.ptp(la_all), np.ptp(lo_all)))
    xlim = (lo_all.min() - pad, lo_all.max() + pad)
    ylim = (la_all.min() - pad, la_all.max() + pad)
    # background straight from the land mask over the whole view (the routing window can be
    # smaller than the official course)
    bg = R.SeaGrid(ylim[0], ylim[1], xlim[0], xlim[1])
    ax.imshow(bg.sea, cmap=ListedColormap([LAND, SEA]), interpolation="nearest", aspect="auto", zorder=0,
              extent=(bg.lons[0] - bg.res / 2, bg.lons[-1] + bg.res / 2,
                      bg.lats[-1] - bg.res / 2, bg.lats[0] + bg.res / 2))
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_aspect(1 / np.cos(np.radians(la_all.mean())))
    ax.tick_params(labelsize=7)
    diff = 100 * (nm / off_nm - 1)
    ax.set_title(f"{leg['year']} {leg['start_port']} → {leg['finish_port']}: algorithm {diff:+.0f}%", fontsize=10)
    ax.legend(loc="lower left", fontsize=7.5)


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "--outliers":
        pct = float(args[1]) if len(args) > 1 else 20.0
        comp = csv.DictReader((R.HERE / "official_comparison.csv").open(encoding="utf-8"))
        rows = [r for r in comp if abs(float(r["model_ports_nm"]) / float(r["official_nm"]) - 1) * 100 > pct]
        rows.sort(key=lambda r: float(r["model_ports_nm"]) / float(r["official_nm"]))
        ids = [r["race_id"] for r in rows]
        out = R.HERE / "plots" / "official_outliers.png"
        title = (f"Races where the algorithm is more than {pct:.0f}% off the official distance, from too short to "
                 "too long\nwhat STI published (black: course with waypoints ◆, or start ▲ / finish ■ areas) "
                 "against the algorithm from the ports (blue: start line ▲, marks ●, finish line ■)")
    else:
        ids = args or DEFAULT
        out = R.HERE / "plots" / f"official_course_{'_'.join(ids)}.png"
        title = ("Official course (black dashed: start ▲, waypoints ◆ with the side they are left on, finish ■)\n"
                 "against the course the algorithm sets from the ports (blue: start line ▲, marks ●, finish line ■)")
    official = {r["race_id"]: r for r in csv.DictReader((R.HERE / "official_distances.csv").open(encoding="utf-8"))}
    legs = {r["race_id"]: r for r in csv.DictReader(R.LEGS.open(encoding="utf-8"))}
    course = defaultdict(list)
    for r in csv.DictReader((R.HERE / "official_courses.csv").open(encoding="utf-8")):
        course[r["race_id"]].append(r)

    ncols = min(NCOLS, len(ids))
    nrows = int(np.ceil(len(ids) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(5.2 * ncols, 5.6 * nrows), squeeze=False)
    for ax in axes.flat[len(ids):]:
        ax.set_visible(False)
    for ax, rid in zip(axes.flat, ids):
        panel(ax, rid, legs[rid], official, course)
    fig.suptitle(title, fontsize=10.5)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print(f"wrote {out.relative_to(R.HERE)}: {len(ids)} races")


if __name__ == "__main__":
    main()
