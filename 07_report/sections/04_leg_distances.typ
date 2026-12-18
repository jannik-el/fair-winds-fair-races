// Leg distances, part of the Data section. Included from report.typ.

== Leg Distances <sec-leg-distances>

The result sheets only give us times, not distances, so in order to compare legs with each other and to model how long a leg takes, we need the length of each leg. For this we use the *course distance* as STI defines it @sti-rules-2025[rule 20.3], the sum of the great-circle distances from the start line, through each waypoint, to the finish line. This is not the distance between the host ports, since the start and finish lines usually lie offshore and some legs even end at sea, and across our legs the course distance ranges from 0.29 to 2.9 times the straight distance between the ports.

For the legs since July 2010 we take the course from YB Tracking, the satellite tracker STI uses, which also records the position of every ship about once per hour. However, the fleet does not always sail the published course, so we only keep a YB course when the ship tracks actually pass its marks. In 2024 Race 2 for example, the fleet passed YB's third waypoint and not the one in the sailing instructions, so the leg is 175 nm rather than the published 210 nm. No archive holds positions from before July 2010, so for 2004–2010 we took the course marks from sailing instructions, notices to mariners, STI news items and ship logs. Where STI also published a distance for a draft course, our course agrees with it to within 4%. Three of these legs (2008–2009) lack a source for one mark, so we estimated it, either from a GPS-checked leg to the same port in another year or from the pattern of STI's draft courses, where the finish line lies a few miles off a lighthouse near the port.

#figure(
  table(
    columns: (auto, auto, auto),
    stroke: none,
    align: (left, right, left),
    table.hline(),
    table.header([*Course source*], [*Legs*], [*Years*]),
    table.hline(stroke: 0.5pt),
    [YB course, checked with GPS], [35], [2010–2025],
    [Documents, complete course], [22], [2004–2010],
    [Documents, one estimated mark], [3], [2008–2009],
    table.hline(),
  ),
  caption: [Source of the course distance for each leg.],
) <tab-leg-distances>

In @tab-leg-distances we show where the course distance of each leg comes from. Together these sources give a course distance for all 60 legs, ranging from 111 nm (2025, Le Havre–Dunkirk) to 2605 nm (2009, Tenerife–Bermuda), with a median of 337 nm. In general we consider only the 35 GPS-checked legs as certain to give the distance the fleet actually raced, and read the document-based distances for 2004–2010 as approximate.
