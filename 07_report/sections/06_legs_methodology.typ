// Stage 3: leg distances and weather, methodology. Included from report.typ.

== Leg Distances and Weather <sec-legs>

The results give only times. To compare legs with each other and to model how long a leg takes we need the length of each leg, and to check whether the weather favours some ships we need the conditions each leg was sailed in. The third stage adds both to every leg.

=== Course Distances <sec-leg-distances>

As the length of a leg we use the *course distance* as STI defines it @sti-rules-2025[rule 20.3], the sum of the great-circle distances from the start line, through each waypoint, to the finish line. This is not the distance between the host ports, since the start and finish lines usually lie offshore and some legs even end at sea,.

For the legs since July 2010 we take the course from YB Tracking, the satellite tracker STI uses, which also records the position of every ship about once per hour. However, the fleet does not always sail the published course, so we only keep a YB course when the ship tracks actually pass its marks. In 2024 Race 2 for example, the fleet passed YB's third waypoint and not the one in the sailing instructions, so the leg is 175 nm rather than the published 210 nm. No archive holds positions from before July 2010, so for 2004–2010 we took the course marks from sailing instructions, notices to mariners, STI news items and ship logs. Three of these legs (2008–2009) lack a source for one mark, so we estimated it, either from a GPS-checked leg to the same port in another year or from the pattern of STI's draft courses, where the finish line lies a few miles off a lighthouse near the port.

=== Weather <sec-weather>

STI uses the same TCF in all conditions. The results do not record the weather, so we took it from the ERA5 reanalysis, which gives hourly estimates of the wind (on a 0.25° grid) and the waves (on a 0.5° grid), accessed through the Open-Meteo API.

The scraped results hold no start times, so we first reconstructed from the finishes when the fleet sailed each leg. A ship's start is its finish time minus its elapsed time, the leg starts with the median start of its earliest class, and it ends with its last finish. For where to take the weather, we use two points per leg, one at the start and one at the finish, each 10 nm off the coast on the shortest route over water between the ports, since STI sets the start and finish lines off the port and not in it.
