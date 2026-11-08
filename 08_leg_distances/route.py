"""Estimate the sailed distance of every race leg as the shortest path over water.

For each leg in legs.csv (start and finish port coordinates):

1. Sea grid. A window around the two ports and the great circle between them is cut from a
   global land mask at 30 arc seconds (~0.9 km, `global-land-mask`, from GEBCO). Large windows
   are coarsened so the grid stays under MAX_CELLS; a coarse cell counts as sea when any of
   its fine cells is sea, which keeps narrow straits (Bosporus, Dardanelles) open.
2. Snap. Each port is moved to the nearest cell of the largest connected body of water in the
   window, so a port inland or on a quay still connects to the sea.
3. Shortest path. Dijkstra over the sea cells with 16 move directions (the 8 neighbours plus
   the knight moves), each edge weighted by its length on the sphere. A move may not cut a
   land corner. Ships prefer open water: a move costs up to (1 + COAST_PENALTY) times its length
   at the coast, fading linearly to its plain length COAST_BAND_NM off. So the route keeps well
   offshore wherever open water exists, and only comes close in port approaches, straits and
   archipelagos. The penalty is graded rather than a hard limit so that a narrow passage (the
   North Channel, the Corsica channel) is still used when sailing round it would be much longer. Narrow water also costs extra, for
   lack of room to manoeuvre: where the water is narrower than MIN_WIDTH_NM (measured as twice
   the largest distance to land within WIDTH_RADIUS_NM), a move costs up to (1 + NARROW_PENALTY)
   times more as the passage closes, so a fleet route takes a wider way round where one exists
   (outside Anholt rather than inside it, the open Kattegat rather than a Danish sound).
4. Start and finish lines. The first and last points of the route OFFSHORE_NM from land. Where
   a port's approach is coastal, so that reaching OFFSHORE_NM off takes more than APPROACH_SHARE
   of the whole route (an archipelago such as Turku's), that line is OFFSHORE_NM along the route
   from the port instead.
5. Marks. A race course is a start line, a few marks the fleet must leave on a given side, and
   a finish line, set with as few marks as possible. So the race part of the route is reduced
   to its fewest straight legs (a minimum-link path): from the start line the course jumps to
   the furthest point of the route still reachable in one straight leg that keeps at least
   MARK_CLEARANCE_NM from land (or as far as the route itself keeps, where it passes closer),
   sets a mark there, and repeats until the finish line. Choosing the furthest point each time
   gives the fewest marks possible among the points of the route.
6. Length. The great-circle length of the course, start line to marks to finish line, in
   nautical miles (1852 m). STI also measures course distances as great circles between the
   middles of the start and finish lines via the waypoints (rule 20, notes). The port
   approaches, outside the race, are smoothed the same way with OFFSHORE_NM as clearance.

This is the shortest possible route over water, not the course sailed: a real course adds
marks, tacking against the wind and keeping clear of the coast, traffic separation schemes and
restricted areas, so the true distance is longer. Legs whose race finished at sea and not in
the next port (see the confidence and note columns of legs.csv) are overestimated.

Writes leg_distances.csv, tracks.geojson and plots/legs_*.png.

    uv run --project 08_leg_distances python 08_leg_distances/route.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from global_land_mask import globe
from scipy.sparse import coo_matrix
from scipy.ndimage import distance_transform_edt, maximum_filter
from scipy.sparse.csgraph import connected_components, dijkstra

HERE = Path(__file__).resolve().parent
LEGS = HERE / "legs.csv"

EARTH_NM = 6371.0088 / 1.852  # mean Earth radius in nautical miles
MASK_RES = 1 / 120  # degrees per land-mask cell (30 arc seconds)
MAX_CELLS = 1_500_000  # grid size limit per leg; larger windows are coarsened
MARGIN_DEG = 1.5  # minimum margin around the ports and the great circle
MARGIN_FRAC = 0.3  # ... or this share of the window's extent, whichever is larger
WINDOW_SCALES = (1, 2, 3)  # margins tried in turn when a port is cut off from the main water
CUT_OFF_NM = 10  # a port whose main water is this much further than its nearest water is cut off
OFFSHORE_NM = 5  # start and finish lines lie about this far off the coast ("approx. 5 nm from" the port in STI's sailing instructions)
COAST_PENALTY = 4.0  # a move at the coast costs this much extra per nm, fading out at COAST_BAND_NM
COAST_BAND_NM = 15  # routes prefer open water: the coast penalty reaches this far out
APPROACH_SHARE = 0.25  # an approach longer than this share of the route counts as coastal
MIN_WIDTH_NM = 30  # water narrower than this (a sound, a gap between islands) costs extra
NARROW_PENALTY = 2.0  # ... up to this much extra per nm in the narrowest water
WIDTH_RADIUS_NM = 10  # the width of the water at a cell is measured within this distance
MARK_CLEARANCE_NM = 5  # a straight course leg between two marks keeps at least this far off land

# (d_row, d_col) of the moves, one direction of each pair (the graph is undirected), and the
# cells each move passes through, which must be sea too, so no move cuts a corner of land
MOVES = {
    (0, 1): [], (1, 0): [], (1, 1): [(0, 1), (1, 0)], (1, -1): [(0, -1), (1, 0)],
    (1, 2): [(0, 1), (1, 1)], (2, 1): [(1, 0), (1, 1)],
    (1, -2): [(0, -1), (1, -1)], (2, -1): [(1, 0), (1, -1)],
}


def haversine_nm(lat1, lon1, lat2, lon2):
    """Great-circle distance in nautical miles (works on arrays)."""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = (np.sin((p2 - p1) / 2) ** 2
         + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_NM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def great_circle(lat1, lon1, lat2, lon2, n=64):
    """Points along the great circle between two points, as (lat, lon) arrays."""
    p = np.radians([lat1, lon1, lat2, lon2])
    v1 = np.array([np.cos(p[0]) * np.cos(p[1]), np.cos(p[0]) * np.sin(p[1]), np.sin(p[0])])
    v2 = np.array([np.cos(p[2]) * np.cos(p[3]), np.cos(p[2]) * np.sin(p[3]), np.sin(p[2])])
    omega = np.arccos(np.clip(v1 @ v2, -1, 1))
    t = np.linspace(0, 1, n)[:, None]
    v = (np.sin((1 - t) * omega) * v1 + np.sin(t * omega) * v2) / np.sin(omega) if omega else v1 + 0 * t
    return np.degrees(np.arcsin(v[:, 2])), np.degrees(np.arctan2(v[:, 1], v[:, 0]))


class SeaGrid:
    """A lat/lon window of the land mask, coarsened by an integer factor. Row 0 is the north edge."""

    def __init__(self, lat_min, lat_max, lon_min, lon_max):
        cells = (lat_max - lat_min) * (lon_max - lon_min) / MASK_RES**2
        self.k = max(1, int(np.ceil(np.sqrt(cells / MAX_CELLS))))
        self.res = self.k * MASK_RES
        r0, r1 = globe.lat_to_index(lat_max), globe.lat_to_index(lat_min)
        c0, c1 = globe.lon_to_index(lon_min), globe.lon_to_index(lon_max)
        r1 = r0 + (r1 - r0) // self.k * self.k
        c1 = c0 + (c1 - c0) // self.k * self.k
        fine_sea = globe._mask[r0:r1, c0:c1]  # the mask is True for water
        h, w = fine_sea.shape[0] // self.k, fine_sea.shape[1] // self.k
        self.sea = fine_sea.reshape(h, self.k, w, self.k).any(axis=(1, 3))
        self.lat0 = globe._lat[r0]  # latitude of the first fine row
        self.lon0 = globe._lon[c0]
        self.lats = self.lat0 - (np.arange(h) + 0.5) * self.res + MASK_RES / 2
        self.lons = self.lon0 + (np.arange(w) + 0.5) * self.res - MASK_RES / 2

    def latlon(self, r, c):
        return self.lats[np.asarray(r)], self.lons[np.asarray(c)]

    def cell(self, lat, lon):
        return int(np.argmin(np.abs(self.lats - lat))), int(np.argmin(np.abs(self.lons - lon)))

    def clear(self, r0, c0, r1, c1):
        """Is the straight line between two cells (in grid space) over water all the way?"""
        n = int(2 * max(abs(r1 - r0), abs(c1 - c0))) + 1
        rr = np.rint(np.linspace(r0, r1, n + 1)).astype(int)
        cc = np.rint(np.linspace(c0, c1, n + 1)).astype(int)
        return bool(self.sea[rr, cc].all())


def _sea_graph(lat1, lon1, lat2, lon2, scale):
    """The sea grid, its graph and the snapped ports for a window around the two points and the
    great circle between them, with the margin multiplied by scale."""
    gl, gn = great_circle(lat1, lon1, lat2, lon2)
    lats = np.r_[gl, lat1, lat2]
    lons = np.r_[gn, lon1, lon2]
    span = max(np.ptp(lats), np.ptp(lons))
    m = scale * max(MARGIN_DEG, MARGIN_FRAC * span)
    grid = SeaGrid(max(lats.min() - m, -85), min(lats.max() + m, 85),
                   max(lons.min() - m, -180), min(lons.max() + m, 180))
    h, w = grid.sea.shape
    index = -np.ones((h, w), dtype=np.int64)
    sea_r, sea_c = np.nonzero(grid.sea)
    index[sea_r, sea_c] = np.arange(len(sea_r))

    # distance to land per cell in nm (cell size in nm at the window's mid latitude)
    mid = np.radians(np.mean(grid.lats))
    to_land = distance_transform_edt(grid.sea, sampling=(grid.res * 60, grid.res * 60 * np.cos(mid)))
    # room to manoeuvre: the local width of the water, twice the largest distance to land within
    # WIDTH_RADIUS_NM (a square window, so the filter is fast). Small in a narrow sound, large off
    # an open coast, where open water lies a few miles out
    rows_r = max(1, int(round(WIDTH_RADIUS_NM / (grid.res * 60))))
    cols_r = max(1, int(round(WIDTH_RADIUS_NM / (grid.res * 60 * np.cos(mid)))))
    width = 2 * maximum_filter(to_land, size=(2 * rows_r + 1, 2 * cols_r + 1))

    # edges of the sea graph
    rows, cols, weights = [], [], []
    for (dr, dc), through in MOVES.items():
        r, c = sea_r, sea_c
        r2, c2 = r + dr, c + dc
        ok = (r2 >= 0) & (r2 < h) & (c2 >= 0) & (c2 < w)
        r, c, r2, c2 = r[ok], c[ok], r2[ok], c2[ok]
        ok = grid.sea[r2, c2]
        for tr, tc in through:
            ok &= grid.sea[r + tr, c + tc]
        r, c, r2, c2 = r[ok], c[ok], r2[ok], c2[ok]
        la, lo = grid.latlon(r, c)
        la2, lo2 = grid.latlon(r2, c2)
        rows.append(index[r, c])
        cols.append(index[r2, c2])
        # ships keep OFFSHORE_NM clear of the coast: a move closer than that costs (1 + COAST_PENALTY)
        # times its length. This only shapes the route; distances are measured on the real lengths
        # graded: full penalty at the coast, fading linearly to none at COAST_BAND_NM off
        near = np.clip(1 - np.minimum(to_land[r, c], to_land[r2, c2]) / COAST_BAND_NM, 0, 1)
        # narrow water costs extra on top, rising to (1 + NARROW_PENALTY) times as it closes
        narrow = np.clip(1 - np.minimum(width[r, c], width[r2, c2]) / MIN_WIDTH_NM, 0, 1)
        weights.append(haversine_nm(la, lo, la2, lo2) * (1 + COAST_PENALTY * near) * (1 + NARROW_PENALTY * narrow))
    n = len(sea_r)
    graph = coo_matrix((np.concatenate(weights), (np.concatenate(rows), np.concatenate(cols))),
                       shape=(n, n)).tocsr()

    # snap both ports to the largest body of water in the window
    _, label = connected_components(graph, directed=False)
    main = np.bincount(label).argmax()
    candidates = np.flatnonzero(label == main)
    cand_lat, cand_lon = grid.latlon(sea_r[candidates], sea_c[candidates])

    def snap(lat, lon):
        d = haversine_nm(lat, lon, cand_lat, cand_lon)
        i = int(np.argmin(d))
        return int(candidates[i]), float(d[i])

    src, snap1 = snap(lat1, lon1)
    dst, snap2 = snap(lat2, lon2)
    # how much further the main body of water is than the nearest water of any kind: large when
    # a port lies on water that is cut off from the main body inside this window
    all_lat, all_lon = grid.latlon(sea_r, sea_c)
    own1 = float(haversine_nm(lat1, lon1, all_lat, all_lon).min())
    own2 = float(haversine_nm(lat2, lon2, all_lat, all_lon).min())
    cut_off = max(snap1 - own1, snap2 - own2)
    return dict(grid=grid, sea_r=sea_r, sea_c=sea_c, to_land=to_land, width=width, graph=graph,
                src=src, dst=dst, snap1=snap1, snap2=snap2, cut_off=cut_off)



def route(lat1, lon1, lat2, lon2, fixed_start=False, fixed_finish=False):
    """Course from (lat1, lon1) to (lat2, lon2). Returns (race distance in nm, info). With
    fixed_start / fixed_finish the given point is the start / finish line itself (a known race
    area at sea), not a port the line still has to be found from."""
    # a window can cut a sea off from the main body of water (the Irish Sea, when the window ends
    # east of the open Atlantic west of Scotland), and a port on it is then snapped across land.
    # So widen the window until both ports lie on the main body, keeping the best attempt
    best = None
    for scale in WINDOW_SCALES:
        built = _sea_graph(lat1, lon1, lat2, lon2, scale)
        if best is None or built["snap1"] + built["snap2"] < best["snap1"] + best["snap2"]:
            best = built
        if built["cut_off"] <= CUT_OFF_NM:
            break
    grid, sea_r, sea_c, to_land, width, graph = (best[k] for k in ("grid", "sea_r", "sea_c", "to_land", "width", "graph"))
    src, dst, snap1, snap2 = best["src"], best["dst"], best["snap1"], best["snap2"]

    cost, pred = dijkstra(graph, directed=False, indices=src, return_predecessors=True)
    path = [dst]
    while path[-1] != src:
        path.append(pred[path[-1]])
    path = path[::-1]
    pr, pc = sea_r[path], sea_c[path]

    # start and finish lines: the first and last points of the route OFFSHORE_NM from land, or,
    # on a coastal leg, OFFSHORE_NM along the route from each port
    along = to_land[pr, pc]
    plat_all, plon_all = grid.latlon(pr, pc)
    step = haversine_nm(plat_all[:-1], plon_all[:-1], plat_all[1:], plon_all[1:])
    run = np.r_[0, np.cumsum(step)]
    out_share = float(step[(along[:-1] >= OFFSHORE_NM) & (along[1:] >= OFFSHORE_NM)].sum() / run[-1])
    off = np.flatnonzero(along >= OFFSHORE_NM)
    limit = APPROACH_SHARE * run[-1]
    coastal_start = len(off) == 0 or run[off[0]] > limit
    coastal_finish = len(off) == 0 or run[-1] - run[off[-1]] > limit
    i0 = int(np.searchsorted(run, OFFSHORE_NM)) if coastal_start else int(off[0])
    i1 = (int(np.searchsorted(run, run[-1] - OFFSHORE_NM, side="right")) - 1 if coastal_finish
          else int(off[-1]))
    if fixed_start:
        i0, coastal_start = 0, False
    if fixed_finish:
        i1, coastal_finish = len(path) - 1, False
    i0 = min(i0, len(path) - 1)
    i1 = max(i1, i0)
    coastal = coastal_start or coastal_finish

    def clear(i, j, cap):
        """Is the straight line from path point i to j over water, and at least as far from land
        as the stretch of route it replaces (capped at cap nm)?"""
        need = min(cap, along[i:j + 1].min())
        n = int(2 * max(abs(pr[j] - pr[i]), abs(pc[j] - pc[i]))) + 1
        rr = np.rint(np.linspace(pr[i], pr[j], n + 1)).astype(int)
        cc = np.rint(np.linspace(pc[i], pc[j], n + 1)).astype(int)
        return bool(grid.sea[rr, cc].all() and (to_land[rr, cc] >= need).all())

    def pull(a, b, cap=OFFSHORE_NM):
        """Fewest straight legs between path indices a and b: from each kept point, jump to the
        furthest later point that clear() allows (greedy, which gives the minimum number of
        legs among the points of the path)."""
        kept = [a]
        while kept[-1] < b:
            i = kept[-1]
            j = i + 1
            while j + 1 <= b and clear(i, j + 1, cap):
                j += 1
            kept.append(j)
        return kept

    def length(idx):
        la, lo = grid.latlon(pr[idx], pc[idx])
        return float(haversine_nm(la[:-1], lo[:-1], la[1:], lo[1:]).sum())

    race = pull(i0, i1, MARK_CLEARANCE_NM) if i1 > i0 else [i0, i0]
    full = pull(0, i0)[:-1] + race + pull(i1, len(path) - 1)[1:]
    race_nm = length(race)
    port_nm = length(full) + snap1 + snap2
    plat, plon = grid.latlon(pr[full], pc[full])
    info = {"cell_km": round(grid.res * 111.2, 2), "port_nm": port_nm, "snap_nm": snap1 + snap2,
            "coastal": coastal, "coastal_start": coastal_start, "coastal_finish": coastal_finish,
            "offshore_share": out_share, "grid": grid,
            # internals, for explain_dijkstra.py
            "sea_rc": (sea_r, sea_c), "cost": cost, "to_land": to_land, "width": width, "grid_path": (pr, pc),
            "race_idx": race, "full_idx": full, "i0": i0, "i1": i1, "n_marks": len(race) - 2,
            "track": (np.r_[lat1, plat, lat2], np.r_[lon1, plon, lon2]),
            "start_line": grid.latlon(pr[i0], pc[i0]), "finish_line": grid.latlon(pr[i1], pc[i1])}
    return race_nm, info


def plot_pages(routed: list[tuple[dict, float, dict]], per_page: int = 12) -> None:
    """One map panel per leg: water, land, the straight line, the route, and the start and
    finish lines OFFSHORE_NM out. Written as plots/legs_<n>.png, 12 legs per page."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    out = HERE / "plots"
    out.mkdir(exist_ok=True)
    for old in out.glob("legs_*.png"):
        old.unlink()
    cmap = ListedColormap(["#a39d8c", "#d6e6f2"])  # land, sea
    for page in range(0, len(routed), per_page):
        chunk = routed[page:page + per_page]
        fig, axes = plt.subplots(3, 4, figsize=(16, 12))
        for ax in axes.flat[len(chunk):]:
            ax.set_visible(False)
        for ax, (leg, nm, info) in zip(axes.flat, chunk):
            g = info["grid"]
            ax.imshow(g.sea, cmap=cmap, interpolation="nearest", origin="upper",
                      extent=(g.lons[0] - g.res / 2, g.lons[-1] + g.res / 2,
                              g.lats[-1] - g.res / 2, g.lats[0] + g.res / 2), aspect="auto")
            lat1, lon1, lat2, lon2 = (float(leg[k]) for k in ("start_lat", "start_lon", "finish_lat", "finish_lon"))
            ax.plot(*great_circle(lat1, lon1, lat2, lon2)[::-1], color="#8a8984", lw=0.8, ls="--")
            tlat, tlon = info["track"]
            ax.plot(tlon, tlat, color="#2a78d6", lw=1.4)
            ax.plot([lon1, lon2], [lat1, lat2], "o", color="#0b0b0b", ms=4)
            for (la, lo), mark in ((info["start_line"], "^"), (info["finish_line"], "s")):
                ax.plot(lo, la, mark, color="#eb6834", ms=7, mec="white", mew=0.8)
            # zoom to the route with some margin, keeping the map roughly to scale
            la_all = np.r_[tlat, lat1, lat2]
            lo_all = np.r_[tlon, lon1, lon2]
            pad = max(0.5, 0.12 * max(np.ptp(la_all), np.ptp(lo_all)))
            ax.set_xlim(lo_all.min() - pad, lo_all.max() + pad)
            ax.set_ylim(la_all.min() - pad, la_all.max() + pad)
            ax.set_aspect(1 / np.cos(np.radians(la_all.mean())))
            ends = [e for e, c in (("start", info["coastal_start"]), ("finish", info["coastal_finish"])) if c]
            flag = f"\n{' and '.join(ends)} {OFFSHORE_NM} nm along the route" if ends else ""
            ax.set_title(f"{leg['year']} {leg['start_port']} → {leg['finish_port']}\n"
                         f"race {nm:.0f} nm, port to port {info['port_nm']:.0f} nm, "
                         f"cell {info['cell_km']} km{flag}", fontsize=8)
            ax.tick_params(labelsize=6)
        fig.suptitle("route (blue), great circle (dashed), ports (black), start ▲ and finish ■ "
                     f"lines (orange); routes prefer open water ({COAST_BAND_NM} nm coast penalty)", fontsize=10)
        fig.tight_layout()
        fig.savefig(out / f"legs_{page // per_page + 1}.png", dpi=110)
        plt.close(fig)


def main() -> None:
    legs = list(csv.DictReader(LEGS.open(encoding="utf-8")))
    results, features, routed = [], [], []
    for leg in legs:
        out = {k: leg[k] for k in ("race_id", "year", "event", "race_number", "start_port",
                                   "finish_port", "confidence")}
        if not leg["start_lat"]:
            results.append(out | {"note": leg["note"]})
            continue
        lat1, lon1, lat2, lon2 = (float(leg[k]) for k in ("start_lat", "start_lon", "finish_lat", "finish_lon"))
        nm, info = route(lat1, lon1, lat2, lon2)
        straight = float(haversine_nm(lat1, lon1, lat2, lon2))
        routed.append((leg, nm, info))
        results.append(out | {
            "straight_nm": round(straight), "race_nm": round(nm), "port_to_port_nm": round(info["port_nm"]),
            "coastal_start": info["coastal_start"], "coastal_finish": info["coastal_finish"],
            "offshore_share": round(info["offshore_share"], 2),
            "n_marks": info["n_marks"],
            "cell_km": info["cell_km"], "note": leg["note"]})
        tlat, tlon = info["track"]
        features.append({"type": "Feature",
                         "properties": {"race_id": int(leg["race_id"]), "year": int(leg["year"]),
                                        "event": leg["event"], "from": leg["start_port"],
                                        "to": leg["finish_port"], "race_nm": round(nm)},
                         "geometry": {"type": "LineString",
                                      "coordinates": [[round(x, 4), round(y, 4)] for x, y in zip(tlon, tlat)]}})
        print(f"{leg['year']} {leg['start_port']:>14} → {leg['finish_port']:<14} race {nm:6.0f} nm "
              f"(port to port {info['port_nm']:5.0f}, straight {straight:5.0f}, cell {info['cell_km']} km"
              f"{', coastal start' if info['coastal_start'] else ''}{', coastal finish' if info['coastal_finish'] else ''})")

    fields = ["race_id", "year", "event", "race_number", "start_port", "finish_port", "straight_nm",
              "race_nm", "n_marks", "port_to_port_nm", "coastal_start", "coastal_finish", "offshore_share",
              "cell_km", "confidence", "note"]
    with (HERE / "leg_distances.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)
    (HERE / "tracks.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}),
                                         encoding="utf-8")
    plot_pages(routed)
    print(f"wrote leg_distances.csv, tracks.geojson and plots/: {len(routed)} of {len(legs)} legs routed")


if __name__ == "__main__":
    main()
