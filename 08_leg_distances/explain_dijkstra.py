"""Explain the routing of route.py step by step on one leg (plots/dijkstra.png).

  (a) The sea grid, and the band within OFFSHORE_NM of land where a move costs
      (1 + COAST_PENALTY) times its length.
  (b) Dijkstra from the start port: the cost of reaching every water cell, spreading out like a
      wave (contours), and the cheapest path to the finish port read back from it. Inset: the 16
      move directions.
  (c) The grid path zigzags along those 16 directions; string pulling keeps only the corners
      needed to stay clear of land.
  (d) The result: start and finish lines OFFSHORE_NM off (or along the route on a coastal
      approach), and the race distance between them.

    uv run --project 08_leg_distances python 08_leg_distances/explain_dijkstra.py [race_id]
"""

from __future__ import annotations

import csv
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

from route import COAST_PENALTY, HERE, LEGS, MOVES, OFFSHORE_NM, haversine_nm, route  # noqa: E402

RACE_ID = 36  # 2015 Kristiansand -> Aalborg: round Skagen, a clear detour
ZOOM_CELLS = 17  # rows of the zoomed grid inset in panel (c); columns make it square on the ground
LAND, SEA, BAND = "#a39d8c", "#d6e6f2", "#f6d3bd"
BLUE, ORANGE, INK, GREY = "#2a78d6", "#eb6834", "#0b0b0b", "#8a8984"


def main() -> None:
    race_id = int(sys.argv[1]) if len(sys.argv) > 1 else RACE_ID
    leg = next(r for r in csv.DictReader(LEGS.open(encoding="utf-8")) if int(r["race_id"]) == race_id)
    lat1, lon1, lat2, lon2 = (float(leg[k]) for k in ("start_lat", "start_lon", "finish_lat", "finish_lon"))
    nm, info = route(lat1, lon1, lat2, lon2)
    g = info["grid"]
    sea_r, sea_c = info["sea_rc"]
    pr, pc = info["grid_path"]
    extent = (g.lons[0] - g.res / 2, g.lons[-1] + g.res / 2, g.lats[-1] - g.res / 2, g.lats[0] + g.res / 2)
    lon_grid, lat_grid = np.meshgrid(g.lons, g.lats)

    # zoom on the route
    tlat, tlon = info["track"]
    pad = max(0.4, 0.15 * max(np.ptp(tlat), np.ptp(tlon)))
    xlim = (tlon.min() - pad, tlon.max() + pad)
    ylim = (tlat.min() - pad, tlat.max() + pad)
    aspect = 1 / np.cos(np.radians(np.mean(ylim)))

    fig, axes = plt.subplots(2, 2, figsize=(12, 11))
    (a, b), (c, d) = axes

    def base(ax, band=False):
        img = np.where(g.sea, 1, 0)
        if band:
            img = np.where(g.sea & (info["to_land"] < OFFSHORE_NM), 2, img)
        ax.imshow(img, cmap=ListedColormap([LAND, SEA, BAND] if band else [LAND, SEA]),
                  vmin=0, vmax=2 if band else 1, extent=extent, interpolation="nearest", aspect="auto")
        ax.plot([lon1, lon2], [lat1, lat2], "o", color=INK, ms=6, zorder=5)
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.set_aspect(aspect)
        ax.tick_params(labelsize=7)

    # (a) grid and coast band
    base(a, band=True)
    a.set_title(f"(a) Sea grid ({g.res * 111.2:.1f} km cells). Within {OFFSHORE_NM} nm of land (orange)\n"
                f"a move costs {1 + COAST_PENALTY:.0f}× its length, so routes keep offshore", fontsize=9)
    a.annotate(leg["start_port"], (lon1, lat1), xytext=(6, 6), textcoords="offset points", fontsize=8)
    a.annotate(leg["finish_port"], (lon2, lat2), xytext=(6, -12), textcoords="offset points", fontsize=8)

    # (b) Dijkstra cost field, with the path read back from it
    base(b)
    cost = np.full(g.sea.shape, np.nan)
    cost[sea_r, sea_c] = info["cost"]
    finite = np.isfinite(cost)
    levels = np.linspace(0, np.nanpercentile(cost[finite], 98), 16)
    cf = b.contourf(lon_grid, lat_grid, cost, levels=levels, cmap="viridis_r", alpha=0.75, extend="max")
    b.contour(lon_grid, lat_grid, cost, levels=levels, colors="white", linewidths=0.3)
    plat, plon = g.latlon(pr, pc)
    b.plot(plon, plat, color=ORANGE, lw=1.8, zorder=4)
    cbar = fig.colorbar(cf, ax=b, shrink=0.75, pad=0.02)
    cbar.set_label("cost from the start port (weighted nm)", fontsize=8)
    cbar.ax.tick_params(labelsize=7)
    b.set_title("(b) Dijkstra expands from the start port, always taking the cheapest cell next;\n"
                "each contour is a wavefront of equal cost. The path (orange) is read back from it",
                fontsize=9)
    # inset: the 16 move directions
    ins = b.inset_axes([0.02, 0.02, 0.24, 0.24])
    ins.set_facecolor("white")
    for (dr, dc) in MOVES:
        for sgn in (1, -1):
            ins.annotate("", (sgn * dc, -sgn * dr), (0, 0),
                         arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7, mutation_scale=6))
    ins.plot(0, 0, "o", color=ORANGE, ms=4)
    ins.set_xlim(-2.6, 2.6)
    ins.set_ylim(-2.6, 2.6)
    ins.set_xticks([])
    ins.set_yticks([])
    ins.set_aspect(1)
    ins.set_title("16 moves", fontsize=7, pad=2)

    # (c) grid path vs string-pulled path
    base(c)
    c.plot(plon, plat, color=GREY, lw=1.0, label=f"grid path ({len(pr)} cells)")
    full = info["full_idx"]
    flat, flon = g.latlon(pr[full], pc[full])
    c.plot(flon, flat, color=BLUE, lw=1.8, label=f"string-pulled ({len(full)} corners)")
    c.plot(flon, flat, "o", color=BLUE, ms=3.5)
    grid_nm = float(haversine_nm(plat[:-1], plon[:-1], plat[1:], plon[1:]).sum())
    pulled_nm = float(haversine_nm(flat[:-1], flon[:-1], flat[1:], flon[1:]).sum())
    c.legend(loc="lower left", fontsize=8, frameon=True)

    # zoom on the actual grid at the sharpest turn of the string-pulled path: every cell drawn,
    # the grid path stepping from cell centre to cell centre, the pulled line cutting across
    turn = 1
    if len(full) > 2:
        v = np.c_[flon, flat]
        d1, d2 = v[1:-1] - v[:-2], v[2:] - v[1:-1]
        cosang = (d1 * d2).sum(1) / (np.linalg.norm(d1, axis=1) * np.linalg.norm(d2, axis=1) + 1e-12)
        turn = 1 + int(np.argmin(cosang))
    cr, cc = pr[full[turn]], pc[full[turn]]
    half_r = ZOOM_CELLS // 2
    half_c = int(round(half_r / np.cos(np.radians(g.lats[cr]))))  # cells are narrower than tall
    r0, r1 = max(cr - half_r, 0), min(cr + half_r + 1, g.sea.shape[0])
    c0, c1 = max(cc - half_c, 0), min(cc + half_c + 1, g.sea.shape[1])
    window = np.where(g.sea[r0:r1, c0:c1], np.where(info["to_land"][r0:r1, c0:c1] < OFFSHORE_NM, 2, 1), 0)
    lon_edges = np.r_[g.lons[c0:c1] - g.res / 2, g.lons[c1 - 1] + g.res / 2]
    lat_edges = np.r_[g.lats[r0:r1] + g.res / 2, g.lats[r1 - 1] - g.res / 2]
    # put the inset in the corner of the panel that hides the fewest points of the route and
    # does not cover the zoomed spot itself
    fx = (np.r_[tlon, g.lons[cc]] - xlim[0]) / (xlim[1] - xlim[0])
    fy = (np.r_[tlat, g.lats[cr]] - ylim[0]) / (ylim[1] - ylim[0])
    corners = [[0.02, 0.55, 0.44, 0.43], [0.54, 0.55, 0.44, 0.43], [0.02, 0.12, 0.44, 0.43],
               [0.54, 0.12, 0.44, 0.43]]

    def covered(box):
        x, y, w_, h_ = box
        inside = (fx >= x) & (fx <= x + w_) & (fy >= y) & (fy <= y + h_ + 0.06)  # + title
        return int(inside[:-1].sum()) + 1000 * bool(inside[-1])

    ins = c.inset_axes(min(corners, key=covered))
    ins.pcolormesh(lon_edges, lat_edges, window, cmap=ListedColormap([LAND, SEA, BAND]), vmin=0, vmax=2,
                   edgecolors="white", linewidth=0.6)
    on = (pr >= r0) & (pr < r1) & (pc >= c0) & (pc < c1)
    ins.plot(plon, plat, color=INK, lw=0.8, zorder=3)
    ins.plot(plon[on], plat[on], "o", color=INK, ms=3, zorder=3)
    ins.plot(flon, flat, color=BLUE, lw=1.8, zorder=4)
    ins.plot(flon, flat, "o", color=BLUE, ms=4, zorder=5)
    ins.set_xlim(lon_edges[0], lon_edges[-1])
    ins.set_ylim(lat_edges[-1], lat_edges[0])
    ins.set_aspect(aspect)
    ins.set_xticks([])
    ins.set_yticks([])
    ins.text(0.02, 0.02, f"{r1 - r0}×{c1 - c0} grid cells\ngrid path (black): cell to cell\n"
             f"pulled line (blue): cuts across", transform=ins.transAxes,
             fontsize=6.5, va="bottom", ha="left", zorder=6,
             bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.9))
    c.indicate_inset_zoom(ins, edgecolor=INK, alpha=0.8)

    c.set_title(f"(c) The grid path zigzags ({grid_nm:.0f} nm); pulling it taut round the corners\n"
                f"that keep it clear of land gives the shortest line ({pulled_nm:.0f} nm)", fontsize=9)

    # (d) the result: start and finish lines and the race distance
    base(d, band=True)
    d.plot(tlon, tlat, color=GREY, lw=1.0, ls="--")
    race = info["race_idx"]
    rlat, rlon = g.latlon(pr[race], pc[race])
    d.plot(rlon, rlat, color=BLUE, lw=2.2)
    (sl, so), (fl, fo) = info["start_line"], info["finish_line"]
    d.plot(so, sl, "^", color=ORANGE, ms=10, mec="white", mew=1, zorder=6)
    d.plot(fo, fl, "s", color=ORANGE, ms=9, mec="white", mew=1, zorder=6)
    how = {False: f"{OFFSHORE_NM} nm off land", True: f"{OFFSHORE_NM} nm along the route"}
    d.set_title(f"(d) Start ▲ and finish ■ lines (start {how[info['coastal_start']]}, finish "
                f"{how[info['coastal_finish']]}):\nrace {nm:.0f} nm, port to port "
                f"{info['port_nm']:.0f} nm", fontsize=9)

    fig.suptitle(f"How a leg is routed: {leg['year']} {leg['start_port']} → {leg['finish_port']}",
                 fontsize=12)
    fig.tight_layout()
    out = HERE / "plots" / ("dijkstra.png" if race_id == RACE_ID else f"dijkstra_{race_id}.png")
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=120)
    print(f"wrote {out.relative_to(HERE)}")


if __name__ == "__main__":
    main()
