# GPS tracks and course marks for the race legs

This folder collects the position data for each race leg in `tallships.db`:

- GPS tracks of the ships, from YB Tracking (2012 to 2025).
- Course marks: start, waypoints and finish, from the YB race setups and from STI documents.
- Start and finish ports, for every leg.
- Course marks from documents for legs without GPS (2004 to 2011). Many are from draft courses or news text. The `evidence` column says which.

Status of the 62 legs: see the table in [Coverage](#coverage).

## Scripts

Run them from the repository root, in this order.

```bash
python 10_race_gps/download_all.py __data_store/__yb_tracking   # YB raw files, positions, index.csv
python 10_race_gps/build_course_marks.py __data_store/__yb_tracking   # course_marks.csv
python 10_race_gps/build_leg_geometry.py   # leg_geometry.csv, one row for each leg
```

`download_all.py` does not download a raw file again if it is already on disk.
`decode.py` decodes the binary YB position file. `download_all.py` uses it.

## Data files

### `__data_store/__yb_tracking/`

YB Tracking is the satellite tracker company that Sail Training International (STI) uses.
Each race has a YB race ID. The viewer is at `https://yb.tl/<YB race ID>`.

| Path | What it is |
|---|---|
| `index.csv` | One row for each YB race ID: kind, database `race_id`, title, dates, ship count, point count, area |
| `positions/<id>.csv.gz` | Decoded GPS points for one YB race, one row for each point |
| `raw/<id>/RaceSetup.json` | Raw race setup from `https://cf.yb.tl/JSON/<id>/RaceSetup`: ships, classes, course, start and stop time |
| `raw/<id>/AllPositions3.bin` | Raw position file from `https://cf.yb.tl/BIN/<id>/AllPositions3` (binary YB format) |
| `course_marks.csv` | Marks and lines from the race setups (see below) |

Columns in `positions/<id>.csv.gz`:

| Column | Meaning |
|---|---|
| `yb_race` | YB race ID |
| `team_id` | Ship ID inside this YB race. It is not the same across races. |
| `ship_name`, `sail_number`, `country` | From `RaceSetup.json` |
| `time_utc`, `unix_time` | Time of the GPS point, UTC |
| `lat`, `lon` | Decimal degrees (WGS84) |

Values in `index.csv` column `kind`:

| kind | Meaning |
|---|---|
| `db_leg` | A leg in `tallships.db`. `db_race_id` gives the `race_id`. |
| `race_not_in_db` | A race with no results in our database |
| `cruise_in_company` | A non-race passage between two host ports |
| `port_programme` | In-port or guest-port programme, not a race |
| `duplicate` | The same race under a second YB ID (`ttsr2015r2`, `blacksea2014_3`, `tsrcustom`) |
| `fleet_tracking` | Long-term tracking of a few ships, not a race |
| `empty` | Setup only, no GPS points (2013) |

Columns in `course_marks.csv`:

| Column | Meaning |
|---|---|
| `source` | `course` = a node of the course line in the viewer. `poi_line` = a line or polygon drawn on the map. |
| `order` | Position along the course line (only for `course`) |
| `name` | The name YB shows, for example `Start`, `WP1`, `Finish Line` |
| `role` | `start`, `waypoint`, `finish`, `exclusion_zone` (traffic separation scheme or no-go area) or `other` |
| `lat`, `lon` | The node, or the mean of the line's nodes |
| `line_nodes` | All nodes of a `poi_line`, as `lat,lon;lat,lon;...` |

The unnamed nodes of the course line are points that YB adds to draw the great circle between two marks.
The script skips them, but it keeps the first and the last node.

### `__data_store/__race_courses/`

| Path | What it is |
|---|---|
| `leg_ports.csv` | Start and finish port of each leg, with coordinates and source. Copied from `08_leg_distances/legs.csv` in PR #17. |
| `document_marks.csv` | Course marks from STI documents (sailing instructions, advance notices), news and ship logs, with the source and the quoted text |
| `leg_geometry.csv` | One row for each leg: ports, YB race ID and point counts, course start and finish, number of waypoints, and `best_data` |

Values of `best_data` in `leg_geometry.csv`:

| Value | Meaning |
|---|---|
| `gps_tracks` | YB GPS tracks of the ships, and YB course marks |
| `course_marks` | No GPS. Start, finish or waypoints from a document. |
| `ports_only` | Only the start and finish ports are known |
| `none` | Not even the ports are known |

## Things to know before you use the data

- The tracks are not cleaned. Some trackers send points before the start or after the finish, for example from the port. Use the race start and stop times in `index.csv`, or the start and finish marks, to cut each track.
- The YB tracker sends about one point each hour. The interval can change between races and ships.
- Races 55 and 56 are the same leg (2023 Lerwick → Arendal, Endurance and Sprint rankings). They use the same YB race.
- In 2016 Race 3 and 2025 Race 3 the race finished at sea. The ships then sailed in company to the next host port. The finish mark is the correct end of the race, not the port.
- `tallships2010r1` has points from 8 July to 13 August 2010, but the race started on 14 July. Cut it to the race before you use it.
- In 2010 the YB ship names have a country suffix and are cut at 16 characters, for example `ALEXANDER VON HU... (GER)`.
- Race 28 (2011) is not named in the results PDF. The elapsed times fit only 2011 Race 1 (Waterford → Greenock), so `leg_ports.csv` uses that leg with confidence `medium`. YB has 2011 Race 2 and Race 3 (`ts_3`, `ts_4`), but not Race 1.
- Some ship names in YB are spelled differently from our database. Match on a normalised name, and check the misses by hand.

## How the binary file is decoded

`AllPositions3.bin` starts with 1 flag byte and a 4-byte reference time.
Then for each ship: a 2-byte ship ID, a 2-byte point count, and the points.
A point is either full (time offset, lat, lon as 32-bit integers) or a delta from the previous point (16-bit values).
Lat and lon are stored in units of 1/100,000 degree.

## How the YB race IDs were found

- The STI tracking page and the Wayback Machine list of archived `yb.tl` links gave most IDs.
- The 2012 IDs follow the pattern `tallshipsleg<n>`. `tallshipsleg0` (Race 1), `tallshipsleg3` (cruise in company) and `tallshipsleg4` (Race 3) were found on 2026-11-12 by testing that pattern.
- The 2010 and 2011 IDs come from Wayback copies of the STI tracking pages (`tallships2010r1`, `ts_2`), and then from testing nearby IDs: `tallships2010r2`, `ts_3`, `ts_4`. 2011 Race 1 (`ts_1`) does not exist on YB.
- Before July 2010 STI used its own tracker (`tallshipsraces.com/Mapping/MapForm.aspx`). The Wayback copies of it are map images only, with no positions.
  The YB server returns HTTP 500 for an ID that does not exist, and sometimes HTTP 503 for an ID that exists. Retry a 503.
- The tracks of the new 2012 legs start and end at the correct ports (median first and last point of the fleet).

## Coverage

Checked on 2026-11-12. Details for each leg are in `leg_geometry.csv`.

| best_data | Legs | race_id |
|---|---|---|
| `gps_tracks` | 36 | 26, 27, 29 to 45, 47 to 50, 52 to 56, 59 to 65, 67 |
| `course_marks` | 20 | 1 to 3, 5 to 9, 11 to 13, 15 to 19, 22 to 24, 28 |
| `ports_only` | 6 | 4 (2005 Newcastle → Fredrikstad), 10 (2007 Toulon → Genoa), 14 (2008 Bergen → Den Helder), 20 and 21 (2009 Baltic), 25 (2010 Istanbul → Lavrion) |

Quality of the document marks (column `confidence` in `document_marks.csv`):

- `high`: coordinates quoted from an STI document or news text.
- `high_draft`: quoted from a draft course in an advance notice (2006, 2009 Atlantic, 2010). The final course can be different.
- `medium`: estimated from a description, for example "15 miles off Ostend".
- `low`: a guess. No source gives the position.
- `none`: the mark is mentioned, but no position is known.

Legs with a start mark but no finish mark: 7, 8, 11, 13.
Before July 2010 STI tracked the fleet from radio position reports twice a day. No archived copy of those positions was found.
