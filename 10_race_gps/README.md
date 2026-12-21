# GPS tracks and course marks for the race legs

This folder collects the position data for each race leg in `tallships.db`:

- GPS tracks of the ships, from YB Tracking (2010 to 2025).
- Course marks: start, waypoints and finish, from the YB race setups and from STI documents.
- Start and finish ports, for every leg.
- Course marks from documents for legs without GPS (2004 to 2011). Many are from draft courses or news text. The `evidence` column says which.
- The course distance of each leg (`course_nm`): start → waypoints → finish, not port to port.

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
| `db_series_part` | One race of a series row in `tallships.db` (2011 Race 2 and Race 3, for race 28) |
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

Most unnamed nodes of the course line are points that YB adds to draw the great circle between two marks.
`course_marks.csv` skips them, but it keeps the first and the last node.
Some unnamed nodes are real turns of the course, so the course distance uses all nodes (see below).

### `__data_store/__race_courses/`

| Path | What it is |
|---|---|
| `leg_ports.csv` | Start and finish port of each leg, with coordinates and source. Copied from `08_leg_distances/legs.csv` in PR #17. |
| `document_marks.csv` | Course marks from STI documents (sailing instructions, advance notices), news and ship logs, with the source and the quoted text |
| `leg_geometry.csv` | One row for each leg: ports, YB race ID and point counts, the course and its distance, checks, and `best_data` (see below) |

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
- Race 28 (2011) is not a leg. It is the 2011 Race Series result: the combined times of Race 1 (Waterford → Greenock), Race 2 (Lerwick → Stavanger) and Race 3 (Stavanger → Halmstad). The times match the STI page "Race Series Results 2011" exactly (Jolie Brise: corrected 3 d 16 h 40 m 04 s). The database stores it as a leg by mistake (`02_parsing/results_parser.py`). Here its course is the 3 races together: Race 1 from documents, Race 2 and Race 3 from YB (`ts_3`, `ts_4`).
- Some ship names in YB are spelled differently from our database. Match on a normalised name, and check the misses by hand.

## How the binary file is decoded

`AllPositions3.bin` starts with 1 flag byte and a 4-byte reference time.
Then for each ship: a 2-byte ship ID, a 2-byte point count, and the points.
A point is either full (time offset, lat, lon as 32-bit integers) or a delta from the previous point (16-bit values).
Lat and lon are stored in units of 1/100,000 degree.

## How to read the Wayback Machine when it blocks scripts

The Wayback Machine answered scripts (curl, Python) with HTTP 429 for hours. A real browser still worked for a while (here: `chrome-devtools-axi open <url>` and `eval "document.body.innerText"`). Useful archived STI addresses:

- `sailtraininginternational.org/page.asp?partid=25` is the "Latest News" page. A copy from a race day shows that day's race report (example: 28 July 2005, the race 4 start).
- `sailtraininginternational.org/page.asp?partid=35` is the news archive. News items have sequential `partid` numbers.
- `tallshipsraces.com/Mapping/MapForm.aspx?RSID=<n>` is the old fleet map (2008 to early 2010). Each ship area holds one position report (`Lat: 44.32N` means 44°32'N). Only one report time is archived for each `RSID`.
- `tallship.typepad.com/my_weblog/2008/07/` and `/08/` are a magazine blog that copied STI's 2008 race updates.

## How the YB race IDs were found

- The STI tracking page and the Wayback Machine list of archived `yb.tl` links gave most IDs.
- The 2012 IDs follow the pattern `tallshipsleg<n>`. `tallshipsleg0` (Race 1), `tallshipsleg3` (cruise in company) and `tallshipsleg4` (Race 3) were found on 2026-11-12 by testing that pattern.
- The 2010 and 2011 IDs come from Wayback copies of the STI tracking pages (`tallships2010r1`, `ts_2`), and then from testing nearby IDs: `tallships2010r2`, `ts_3`, `ts_4`. 2011 Race 1 (`ts_1`) does not exist on YB.
- Before July 2010 STI used its own tracker (`tallshipsraces.com/Mapping/MapForm.aspx`). The Wayback copies of it are map images only, with no positions.
  The YB server returns HTTP 500 for an ID that does not exist, and sometimes HTTP 503 for an ID that exists. Retry a 503.
- The tracks of the new 2012 legs start and end at the correct ports (median first and last point of the fleet).

## Course distance

`course_nm` in `leg_geometry.csv` is the length of the course: the sum of the great-circle distances from the start, through the waypoints, to the finish.
STI measures course distances in the same way (rule 20.3).
It is not the distance between the ports, and it is not the distance that a ship sailed.

| Column | Meaning |
|---|---|
| `course_source` | `yb_setup` (the course in the YB race setup), `document`, or both (race 28) |
| `course_points` | The marks in order, with their positions |
| `course_nm` | Course length in nautical miles |
| `course_complete` | 1 = start and finish marks are known. 0 = a port replaces the missing start or finish mark. |
| `course_quality` | The worst source used: `yb_setup`, `high`, `high_draft`, `medium`, `analog`, `rule`, `low`, `port` |
| `course_verified` | 1 = YB course, and the GPS tracks pass its marks. Use these legs when the distance must be real. |
| `marks_check` | For each YB mark, the share of ships whose track passed within 10 nm of it |
| `yb_course_nm` | The course length that YB stores (km, converted to nm). A check only. |
| `official_nm` | The distance that STI published, when found |
| `port_to_port_straight_nm` | Great circle between the ports, for comparison only |

What the checks showed:

- The YB course is the course that was sailed. In 2024 Race 2 (race 60), 93% of ships passed the YB waypoint 3, and no ship passed the waypoint 3 in the sailing instructions. STI changed some courses after it published them (race 47, 60, 61, 63, 65), so a published `official_nm` can be from an older course.
- For YB legs, `course_nm` and `yb_course_nm` agree within 2 nm. The exceptions are race 60 (YB stores the length of the older course) and race 28 (its Race 1 is not on YB).
- A low share at the finish in `marks_check` means that the race ended at its time limit. Example: race 36, where only 22% of ships reached the finish line and 67 of 71 ships "finished" at the time limit. In these races the ships sailed less than `course_nm`.
- The document courses from STI drafts agree with STI's distances within 4%: race 5 (793 against 793), 6 (602 against 590), 9 (320 against 324), 10 (215 against 218), 16 (2605 against 2600), 19 (2341 against 2350).
- A fixed distance from the coast is not a usable rule for all years. On the verified legs the start mark is 10 to 69 nm from the port (middle half), and the finish mark 20 to 65 nm.
- The same port in two different years has marks a median of 6 nm apart (13 port pairs). The exceptions are ports at the end of a long river or channel (Antwerp start 244 nm, Dublin finish 98 nm). This is the base of the `analog` marks.
- Race 11, with an estimated finish, gives 616 nm. STI wrote "some 600" and a crew blog "approx 650". Race 20, from STI reports and a crew account, also agrees (426 against 420).
- A found waypoint can change a distance a lot. Race 14 (2008 Bergen → Den Helder) went by a waypoint "ten miles off Aberdeen", so its course is 622 nm and not the 467 nm of a direct line. Legs whose waypoints are not known (race 21, and the later waypoints of race 14) can be too short.
- Crew accounts are a good source for old races. The account of the yacht Orion gave the start line, both waypoints and the course option of race 20.
- The routing model of PR #17 is not a replacement for missing marks. On 35 YB legs its error was 18% (median), and between 0.22 and 1.92 times the real course.

## Coverage

Checked on 2026-11-12. Details for each leg are in `leg_geometry.csv`.

| best_data | Legs | race_id |
|---|---|---|
| `gps_tracks` | 37 | 26 to 45, 47 to 50, 52 to 56, 59 to 65, 67 (28 is the 2011 series) |
| `course_marks` | 25 | 1 to 25 |

Course distance:

| Status | Legs | race_id |
|---|---|---|
| Verified with GPS (`course_verified = 1`) | 36 rows, 35 legs | all `gps_tracks` legs except 28 |
| Complete course from documents | 23 | 1 to 10, 12, 13, 15 to 20, 22 to 25, and 28 (Race 1) |
| Course with one estimated mark (`analog` or `rule`) | 3 | 11 (finish), 14 (finish), 21 (finish) |

Quality of the document marks (column `confidence` in `document_marks.csv`):

- `high`: coordinates quoted from an STI document, a notice to mariners or news text.
- `high_draft`: quoted from a draft course (2006, 2007 Mediterranean, 2009 Atlantic, 2010). The final course can be different.
- `medium`: estimated from a description, for example "15 miles off Ostend", or the position of a named lighthouse.
- `analog`: no source for this race. The mark is copied from a verified YB race at the same port in a different year (race 21).
- `rule`: no source for this race. The mark follows the STI pattern in the 2006 to 2010 draft courses: start "in area 5 miles off" the port entrance, finish line 3 to 10 miles from a lighthouse near the port (races 11 and 14).
- `low`: a guess. No source gives the position.
- `none`: the mark is mentioned, but no position is known.

Before July 2010 STI tracked the fleet from radio position reports twice a day. No archived copy of those positions was found.
The 2007 Baltic courses come from the Finnish Notices to Mariners (TM 18/2007, item 309), which copy the Swedish notice.
