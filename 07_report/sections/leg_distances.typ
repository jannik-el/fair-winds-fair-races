// Leg distances, part of the Data section. Included from report.typ.

== Leg distances <sec-leg-distances>

The result sheets only give us times, not distances, so in order to compare legs with each other and to turn elapsed times into average speeds, we need the length of each leg. For this we use the *course distance* as STI defines it in its racing rules (rule 20.3), which is the sum of the great-circle distances from the start line, through each waypoint, to the finish line. This is neither the distance between the host ports nor the distance a ship actually sailed, since the start and finish lines usually lie offshore, and some races even end at sea, after which the fleet sails in company to the host port (2016 Race 3, 2025 Race 3). Across our legs the course distance ranges from 0.29 to 2.9 times the straight distance between the ports, so the port positions alone are a poor proxy for how far a leg actually is.

Since July 2010 STI has tracked the fleet with YB Tracking, which publishes a setup file with the course line for each race, and a binary file with the position of every ship, at about one point per hour. We found the YB race IDs on STI's tracking pages, in Wayback Machine copies of them, and by testing IDs that follow the same naming pattern, and we then wrote a decoder for the binary position format. Before July 2010 no positions have been archived, so for 2004–2010 we instead took the course marks from sailing instructions, advance notices, notices to mariners, STI news items and ship logs. Each mark is stored with its source, the quoted text and a confidence level, which is _high_ when the coordinates are quoted, _draft_ when they are quoted from a course that may have changed later, _medium_ when estimated from a description such as "15 miles off Ostend", and _low_ when it is a guess.

However, a published course is not always the course that was sailed. In order to check this, we computed for every YB mark the share of ship tracks that pass within 10 nm of it. In 2024 Race 2 for example, 93% of the ships passed YB's third waypoint, while none passed the third waypoint given in the sailing instructions, so the course that was sailed is 175 nm, whereas STI published 210 nm. STI changed four more courses after publication in the same way, which is why we prefer the GPS-checked course over a published figure. For the YB legs our computed lengths agree with the lengths YB stores to within 0.4 nm for three quarters of the legs, and on the six legs where both exist, the document courses agree with STI's published distances to within 4%. The same check also shows which races ended at the time limit: in 2015 Race 2 only 22% of the ships reached the finish line, meaning most of the fleet sailed less than the course distance.

#figure(
  table(
    columns: (auto, auto, auto),
    stroke: none,
    align: (left, right, left),
    table.hline(),
    table.header([*Course source*], [*Legs*], [*Years*]),
    table.hline(stroke: 0.5pt),
    [YB course, checked with GPS], [35], [2010–2025],
    [Documents, complete course], [19], [2004–2010],
    [Documents, port for a missing mark], [5], [2005–2009],
    [No course (ports only)], [1], [2008],
    table.hline(),
  ),
  caption: [Source of the course distance for each leg.],
) <tab-leg-distances>

In @tab-leg-distances we show where the course distance of each leg comes from. Together these sources give a course distance for 59 of the 60 legs, ranging from 111 nm (2025, Le Havre–Dunkirk) to 2605 nm (2009, Tenerife–Bermuda), with a median of 330 nm. In general we consider only the 35 GPS-checked legs as certain to give the distance that was actually raced, while the document-based distances for 2004–2010 should be read as approximate.
