# Leg distances

Estimates how far each race leg in the database is, as the shortest route over water between the
start and finish lines. The database has the ports of each leg but no distances.

```bash
uv run --project 08_leg_distances python 08_leg_distances/route.py         # ~40 s
uv run --project 08_leg_distances python 08_leg_distances/check_speeds.py
```

## Files

| file | what |
|---|---|
| `legs.csv` | **input**, one row per leg in `tallships.db` (`race_id`): start and finish port with coordinates, a confidence rating, source and note. Seeded from `03_eda/race_map/race-legs.json` on the `jannik-eda` branch; edit by hand. |
| `route.py` | the routing, see below |
| `leg_distances.csv` | output: `race_nm` (start line to finish line), `port_to_port_nm`, `straight_nm` (great circle between the ports) |
| `tracks.geojson` | output: the routes, port to port |
| `plots/legs_*.png` | one map per leg, to check the routes by eye |
| `check_speeds.py`, `plots/speeds.png` | sanity check: the speed each distance implies for the leg's fleet |

## The algorithm (`route.py`)

1. **Sea grid.** A window around the two ports and the great circle between them is cut from a
   global land mask at 30 arc seconds, about 0.9 km (`global-land-mask`). Large windows (the
   Atlantic legs) are coarsened to stay under 1.5 M cells. A coarse cell is water if any of its
   fine cells is, so narrow straits such as the Bosporus stay open.
2. **Snap.** Each port moves to the nearest cell of the largest body of water in the window.
3. **Route.** Dijkstra over the water cells, 16 move directions, each move weighted by its length
   on the sphere. Moves close to land cost more, up to twice their length right at the coast and
   fading out at 10 nm off, because ships keep clear of the coast. This only shapes the route:
   every distance is measured on the real lengths.
4. **Start and finish lines.** The first and last points of the route 10 nm or more from land
   (`OFFSHORE_NM`). Where the water never gets that wide, such as an archipelago, 80 % of the
   route's furthest distance from land is used instead.
5. **Smoothing.** The grid path zigzags, so its corners are pulled straight: from each kept point
   the path jumps to the furthest later point that can be reached in a straight line over water.
6. **Length.** The great-circle length of the smoothed path between the two lines, in nautical
   miles.

## Limits

The result is the shortest route over water, not the course the ships sailed. A real course
adds turning marks, tacking against the wind, traffic separation schemes and restricted areas,
so the true distance is longer. `check_speeds.py` shows where this matters. The median leg comes
out at about 5 kn, which is plausible for tall ships, and the outliers are known cases:

- **Too fast:** the race finished at sea before the next port. Examples are 2016 Cádiz → A Coruña
  (finished off Sines), 2025 Aberdeen → Kristiansand (finished in the North Sea) and 2010
  Garibaldi (stopped at sea for lack of wind). The `note` column of `legs.csv` records these.
- **Too slow:** a short hop sailed over a longer course, such as 2024 Tallinn → Turku,
  2019 Aalborg → Fredrikstad and 2018 Liverpool → Dublin.

Two legs are not routed: the 2011 results table does not say which of the three 2011 legs it is,
and the 2023 sprint is a ranking within race 3, not a leg of its own.
