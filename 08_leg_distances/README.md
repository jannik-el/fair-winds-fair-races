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
| `check_speeds.py`, `plots/speeds.png`, `speed_check.csv` | sanity check: the speed each distance implies for the leg's fleet (official distance where known), with the reason for an implausible one: finished early, stopped race, few real times (most of the fleet at the time limit, so only the fast ships are timed), long course |
| `official_distances.csv`, `official_courses.csv` | ground truth: official course distances from STI documents (and three news figures), with start and finish areas and, where published, the waypoints |
| `compare_official.py` | model against the official distances: `plots/official_vs_model.png`, `official_comparison.csv` (`--sensitivity` also varies the two clearances) |
| `plot_official_course.py` | what STI published against the course the algorithm sets: `plots/official_course_<ids>.png`, and with `--outliers` every race more than 20 % off, `plots/official_outliers.png` |
| `explain_dijkstra.py`, `plots/dijkstra.png` | the routing step by step on one leg (default 2015 Kristiansand → Aalborg; pass another `race_id`) |

## The algorithm (`route.py`)

1. **Sea grid.** A window around the two ports and the great circle between them is cut from a
   global land mask at 30 arc seconds, about 0.9 km (`global-land-mask`). Large windows (the
   Atlantic legs) are coarsened to stay under 1.5 M cells. A coarse cell is water if any of its
   fine cells is, so narrow straits such as the Bosporus stay open.
2. **Snap.** Each port moves to the nearest cell of the largest body of water in the window.
3. **Route.** Dijkstra over the water cells, 16 move directions, each move weighted by its length
   on the sphere. Ships prefer open water: a move at the coast costs 5 times its length
   (`COAST_PENALTY = 4`), fading linearly to its plain length 15 nm off (`COAST_BAND_NM`). So the
   route keeps well offshore wherever open water exists and only comes close in port approaches,
   straits and archipelagos. The penalty is graded rather than a hard limit: with a hard limit
   routes sailed round Ireland to avoid the North Channel and round Sardinia to avoid the
   Corsica channel. The penalty only shapes the route; every distance is measured on the real
   lengths.
   Narrow water also costs extra, for lack of room to manoeuvre: the width of the water at a
   cell is twice the largest distance to land within 10 nm of it (`WIDTH_RADIUS_NM`), and where
   it is below 30 nm (`MIN_WIDTH_NM`) a move costs up to 3 times more as the passage closes
   (`NARROW_PENALTY = 2`). So the route takes a wider way round where one exists, e.g. outside
   Anholt rather than between Anholt and Djursland. Where every way is narrow (into the Baltic),
   it still takes the shortest: the Øresund, not the Great Belt that deep-draught ships actually
   use, because the land mask has no water depth.
4. **Start and finish lines.** The first and last points of the route 5 nm from land. Where a
   port's approach is coastal, so that getting 5 nm off takes more than a quarter of the route
   (`APPROACH_SHARE`, e.g. Turku's archipelago), that line is 5 nm along the route from the port
   instead (`coastal_start`, `coastal_finish` in the output).
5. **Marks.** A race course is a start line, a few marks the fleet leaves on a given side, and a
   finish line, with as few marks as possible. The race part of the route is reduced to its
   fewest straight legs: from the start line the course jumps to the furthest point of the route
   still reachable in one straight leg at least 5 nm off land (`MARK_CLEARANCE_NM`), sets a mark
   there, and repeats to the finish line. This is the "string drawn taut" round the marks of STI
   rule 17.1. The port approaches outside the race are straightened the same way.
6. **Length.** The great-circle length of the smoothed path between the two lines, in nautical
   miles. STI also measures course distances as great circles between the middles of the start
   and finish lines (notes to rule 20).

## What the rule book says

The STI Racing Rules 2025 set no minimum distance from the coast, so the 5 nm is an assumption, taken from the sailing instructions, which put the start "approx. 5 nm from" the port; it is
about where start and finish lines are laid and how far ships stay off. The rules that bear on
the method: rule 17.1 (the course is the wake "drawn taut" round the marks, i.e. string pulling),
rule 17.3 (traffic separation schemes and restricted areas may be exclusion zones that ships
should not enter, one reason real courses keep off busy coasts), rule 20.3 and its notes
(distances are great circles between the middles of the start and finish lines, and the
"shortest navigable distance" to the finish), and the race categories (category 2 races may run
"along or not far removed from shorelines", so coastal legs exist).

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

## Validation against official distances

STI's sailing instructions and advance notices give the official course distance for 11 races
(2018, 2019, 2024, 2025). Where they publish the course coordinates, the great circles through
start, waypoints and finish reproduce STI's own figure to within 1 nm, so STI measures distances
the way this model does. Against those 11 races the model from the ports is right on average
(median +1 %) but off by 20 % for a typical race (median absolute error). The clearances barely
matter (19-20 % for any combination of 5 or 10 nm lines and 2, 5 or 10 nm legs). The large
errors have two causes the model cannot know:

- **Deliberately long courses.** STI adds waypoints to lengthen a short hop: 2024 Tallinn → Turku
  went round a mark at 58°45'N 20°E (210 nm official, 93 nm modelled), 2019 Fredrikstad → Aarhus
  (357 vs 186 nm), 2018 Sunderland → Esbjerg (408 vs 325 nm).
- **Finishes short of the next port.** 2025 Le Havre → Dunkirk finished off the Somme, 2025
  Aberdeen → Kristiansand off southern Norway, 2018 Stavanger → Harlingen north of the German
  Bight, so the model is too long.

Given the official start and finish areas, the model is within 5 % for the races without added
waypoints (2024 Klaipėda → Helsinki 275 vs 280 nm, Mariehamn → Szczecin 383 vs 387 nm, 2025 Aberdeen →
Kristiansand 263 vs 265 nm).
