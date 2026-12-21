// Stage 3: leg distances and weather, results. Included from report.typ.

== Leg Distances and Weather <sec-legs-results>

=== Course Distances

In @tab-leg-distances we show where the course distance of each leg comes from. Together these sources give a course distance for all 60 legs, ranging from 111 nm (2025, Le Havre–Dunkirk) to 2605 nm (2009, Tenerife–Bermuda), with a median of 337 nm. In general we consider only the 35 GPS-checked legs as certain to give the distance the fleet actually raced, and read the document-based distances for 2004–2010 as approximate. Across the legs, the course distance ranges from 0.29 to 2.9 times the straight distance between the ports. Where STI also published a distance for a draft course, our course agrees with it to within 4%.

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

=== Weather

The fleet's time window could be reconstructed for 53 of the 62 scored legs, with a median length of 97 hours. This gives the hourly wind and waves at both points for 52 legs, which the later sections summarise in two ways. The TCF evaluation uses the leg-mean, the mean over all hours of the leg at both points (@sec-tcf-eval), and the time prediction uses the start wind, the mean over the first 24 hours at the start point (@sec-tp-unseen). Over the first 24 hours, the mean wind of a leg ranges from 5 to 20 kn, with a median of 11 kn, and the mean significant wave height from 0.2 to 1.8 m, with a median of 0.7 m.
