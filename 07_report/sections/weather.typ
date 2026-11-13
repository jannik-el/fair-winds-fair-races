// Weather conditions, part of the Data section. Included from report.typ.

== Weather Conditions <sec-weather>

A fixed TCF is used in all conditions, so in order to check whether light or heavy weather favours some ships, we need to know the wind and waves each leg was sailed in. The results do not record the weather, so we took it from the ERA5 reanalysis, which gives hourly estimates of the wind (on a 0.25° grid) and the waves (on a 0.5° grid), accessed through the Open-Meteo API.

The database holds no start times, so we first reconstructed when each leg was sailed from its finishes. A ship's start is its finish time minus its elapsed time, the leg starts with the median start of its earliest class, and it ends with its last finish. This gives a time window for 53 of the 62 races, with a median length of 97 hours. For where to take the weather, we use two points per leg, one at the start and one at the finish, each 10 nm off the coast on the shortest route over water between the ports, since the start and finish lines are set off the port and not in it.

This gives the hourly wind and waves at both points for 52 legs, which the later sections summarise in two ways. The TCF evaluation uses the leg-mean, the mean over all hours of the leg at both points (@sec-tcf-eval), and the time prediction uses the start wind, the mean over the first 24 hours at the start point (@sec-tp-unseen). Over the first 24 hours, the mean wind of a leg ranges from 5 to 20 kn, with a median of 11 kn, and the mean significant wave height from 0.2 to 1.8 m, with a median of 0.7 m.

We will however concede that the weather at two points is a coarse measure of what a fleet sailed through, especially on the longer legs, where the conditions in the middle of the leg are not covered. Furthermore, the points are estimated from the ports and not taken from the course marks of @sec-leg-distances, so on legs that end at sea they can lie some distance from where the race actually finished.
