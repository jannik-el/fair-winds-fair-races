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
   land corner.
4. Smoothing. A grid path zigzags, so it is too long even with 16 directions. Its corners are
   pulled straight (string pulling): from each kept point the path jumps to the furthest later
   point that can be reached by a straight line over water. What is left is the shortest
   any-angle path a ship could sail without crossing land.
5. Length. The great-circle length of the smoothed path, plus the two snap distances, in
   nautical miles (1852 m).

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
from scipy.ndimage import distance_transform_edt
from scipy.sparse.csgraph import connected_components, dijkstra

HERE = Path(__file__).resolve().parent
LEGS = HERE / "legs.csv"

EARTH_NM = 6371.0088 / 1.852  # mean Earth radius in nautical miles
MASK_RES = 1 / 120  # degrees per land-mask cell (30 arc seconds)
MAX_CELLS = 1_500_000  # grid size limit per leg; larger windows are coarsened
MARGIN_DEG = 1.5  # minimum margin around the ports and the great circle
MARGIN_FRAC = 0.3  # ... or this share of the window's extent, whichever is larger
OFFSHORE_NM = 10  # start and finish lines lie about this far off the coast
COAST_PENALTY = 1.0  # extra cost of sailing right at the coast, fading out at OFFSHORE_NM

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


def route(lat1, lon1, lat2, lon2):
    """Shortest any-angle path over water. Returns (distance_nm, path_lats, path_lons, info)."""
    gl, gn = great_circle(lat1, lon1, lat2, lon2)
    lats = np.r_[gl, lat1, lat2]
    lons = np.r_[gn, lon1, lon2]
    span = max(np.ptp(lats), np.ptp(lons))
    m = max(MARGIN_DEG, MARGIN_FRAC * span)
    grid = SeaGrid(max(lats.min() - m, -85), min(lats.max() + m, 85),
                   max(lons.min() - m, -180), min(lons.max() + m, 180))
    h, w = grid.sea.shape
    index = -np.ones((h, w), dtype=np.int64)
    sea_r, sea_c = np.nonzero(grid.sea)
    index[sea_r, sea_c] = np.arange(len(sea_r))

    # distance to land per cell in nm (cell size in nm at the window's mid latitude)
    mid = np.radians(np.mean(grid.lats))
    to_land = distance_transform_edt(grid.sea, sampling=(grid.res * 60, grid.res * 60 * np.cos(mid)))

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
        # ships keep clear of the coast: an edge costs up to (1 + COAST_PENALTY) times its length
        # the closer it runs to land than OFFSHORE_NM. This only shapes the route; distances are
        # measured on the real lengths afterwards
        near = np.clip(1 - np.minimum(to_land[r, c], to_land[r2, c2]) / OFFSHORE_NM, 0, 1)
        weights.append(haversine_nm(la, lo, la2, lo2) * (1 + COAST_PENALTY * near))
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

    _, pred = dijkstra(graph, directed=False, indices=src, return_predecessors=True)
    path = [dst]
    while path[-1] != src:
        path.append(pred[path[-1]])
    path = path[::-1]
    pr, pc = sea_r[path], sea_c[path]

    # start and finish lines: the first and last points of the route OFFSHORE_NM or more from
    # land. Where the route never gets that far out (narrow sounds, archipelagos), 80 % of its
    # furthest distance from land counts instead
    along = to_land[pr, pc]
    threshold = min(OFFSHORE_NM, 0.8 * along.max())
    off = np.flatnonzero(along >= threshold)
    i0, i1 = int(off[0]), int(off[-1])

    def pull(a, b):
        """String pulling between path indices a and b: from each kept point, jump to the
        furthest later point still in straight sight over water."""
        kept = [a]
        while kept[-1] < b:
            i = kept[-1]
            j = i + 1
            while j + 1 <= b and grid.clear(pr[i], pc[i], pr[j + 1], pc[j + 1]):
                j += 1
            kept.append(j)
        return kept

    def length(idx):
        la, lo = grid.latlon(pr[idx], pc[idx])
        return float(haversine_nm(la[:-1], lo[:-1], la[1:], lo[1:]).sum())

    race = pull(i0, i1) if i1 > i0 else [i0, i0]
    full = pull(0, i0)[:-1] + race + pull(i1, len(path) - 1)[1:]
    race_nm = length(race)
    port_nm = length(full) + snap1 + snap2
    plat, plon = grid.latlon(pr[full], pc[full])
    info = {"cell_km": round(grid.res * 111.2, 2), "port_nm": port_nm, "snap_nm": snap1 + snap2,
            "offshore": threshold == OFFSHORE_NM, "threshold_nm": threshold, "grid": grid,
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
    cmap = ListedColormap(["#e9e4d8", "#d6e6f2"])  # land, sea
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
            flag = "" if info["offshore"] else f"  (lines {info['threshold_nm']:.0f} nm off)"
            ax.set_title(f"{leg['year']} {leg['start_port']} → {leg['finish_port']}\n"
                         f"race {nm:.0f} nm, port to port {info['port_nm']:.0f} nm, "
                         f"cell {info['cell_km']} km{flag}", fontsize=8)
            ax.tick_params(labelsize=6)
        fig.suptitle("route (blue), great circle (dashed), ports (black), start ▲ and finish ■ "
                     f"lines {OFFSHORE_NM} nm offshore (orange)", fontsize=10)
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
            "offshore_found": info["offshore"], "cell_km": info["cell_km"], "note": leg["note"]})
        tlat, tlon = info["track"]
        features.append({"type": "Feature",
                         "properties": {"race_id": int(leg["race_id"]), "year": int(leg["year"]),
                                        "event": leg["event"], "from": leg["start_port"],
                                        "to": leg["finish_port"], "race_nm": round(nm)},
                         "geometry": {"type": "LineString",
                                      "coordinates": [[round(x, 4), round(y, 4)] for x, y in zip(tlon, tlat)]}})
        print(f"{leg['year']} {leg['start_port']:>14} → {leg['finish_port']:<14} race {nm:6.0f} nm "
              f"(port to port {info['port_nm']:5.0f}, straight {straight:5.0f}, cell {info['cell_km']} km"
              f"{'' if info['offshore'] else f', lines only {info["threshold_nm"]:.1f} nm off'})")

    fields = ["race_id", "year", "event", "race_number", "start_port", "finish_port", "straight_nm",
              "race_nm", "port_to_port_nm", "offshore_found", "cell_km", "confidence", "note"]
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
