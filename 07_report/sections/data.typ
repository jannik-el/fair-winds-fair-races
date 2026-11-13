// Data section. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov, data-overview-rows, data-overview-total

We collected all race results from the result PDFs that STI publishes, scraping them from the sailonboard.com prize archive and STI's own website. In total we collected #dov.n-docs documents, covering #dov.n-events events from #dov.first-year to #dov.last-year. For 2013 only a prize list exists, so that year has no results.

The PDFs were not uniform. Most had a text layer that we could read directly, but some were scanned images, so we checked each page and sent the scanned ones to OCR (RapidOCR). A parser then extracted one row per vessel per race. Because the OCR output was noisy (for example "Z" read for "2"), the parser flagged the rows it could not repair for review instead of guessing them. We then checked the flagged rows by hand against the page, confirming #dov.n-checked and correcting #dov.n-corrected, so no race entry is still flagged.

The results often spell the same vessel differently across years, so we merged all spellings into one vessel, automatically where the names matched and by hand otherwise. This gave #dov.n-vessels vessels, the pool for the annotation step. #dov.n-racing-vessels of them have race results, and #dov.n-prize-only appears only in the 2023 prize list. @tab-vessels gives an overview by class.

#figure(
  text(size: 8.5pt, table(
    columns: 5,
    align: (left, right, right, right, right),
    stroke: none,
    table.vline(x: 2, stroke: 0.5pt),
    table.hline(),
    table.header([*Class*], [*Vessels*], [*Entries*], [*Text*], [*OCR*]),
    table.hline(stroke: 0.5pt),
    ..data-overview-rows,
    table.hline(stroke: 0.5pt),
    ..data-overview-total,
    table.hline(),
  )),
  caption: [Vessels in the results by class (the class a vessel raced in most often). We split the race
    entries by whether we read them from the PDF text layer or by OCR. "?" is no class printed. OCR includes the rows corrected by hand. The table leaves out the #dov.n-prize-only vessel that appears only in the 2023 prize list.],
) <tab-vessels>

== Participation

 Following the data extraction we compile all results in the following figures. 
 In @fig-class-competitors we show the total participants for each race distributed by class, and the proportion of vessels which finished in at least one leg of the race.

#import "../generated/class_competitors.typ": competitors
#import "../generated/vessel_events.typ": vessel-events

We have results for #competitors.n-events events: #competitors.n-main editions of The Tall Ships Races and #competitors.n-other smaller regattas. Before 2020 the main races drew up to #competitors.main-before-max vessels (#competitors.biggest); 2011 shows only 24 because we have the results of just one of its races. Since 2022 the fleets have been smaller, #competitors.main-since-min to #competitors.main-since-max vessels, and the smaller regattas drew #competitors.other-min to #competitors.other-max each. In the main races the classes are fairly balanced (A #competitors.share-main.A%, B #competitors.share-main.B%, C #competitors.share-main.C%, D #competitors.share-main.D% of the vessels), while the smaller regattas lean towards the large ships (A and B together #(competitors.share-other.A + competitors.share-other.B)%). Most vessels complete their race: in the median event #competitors.fin-median% of the fleet finished at least one leg, the lowest share being #competitors.fin-min% in #competitors.fin-min-event, and in #competitors.fin-all events every vessel finished.

The fleet consists of a small core of regular participants and many one-off entrants (@fig-vessel-events). Of the #vessel-events.n vessels, #vessel-events.n-one (#vessel-events.pct-one%) took part in a single event only, while #vessel-events.n-ten-plus took part in ten or more; #vessel-events.top-vessel did so most often, in #vessel-events.top-events events and #vessel-events.top-races races. This is why the annotation concentrates on the vessels with at least five races. 

#figure(
  image("../generated/class_competitors.svg", width: 100%),
  caption: [Competing vessels per class at every event. We count each vessel once per event, in
    the class it raced in most often there; "?" is no class printed. The number after a bar is the
    event's total; the black tick marks the vessels that finished at least one leg, and "% fin." their share of the fleet. We label the main Tall Ships Races by year alone.],
) <fig-class-competitors>

#figure(
  image("../generated/vessel_events.svg", width: 100%),
  caption: [Number of events each of the #vessel-events.n vessels took part in. A vessel counts
    for an event when it entered at least one of its races, whether it finished or not. Logarithmic count axis.],
) <fig-vessel-events>

== Race Times and the Time Correction Factor <sec-race-times>

#import "../generated/elapsed_distribution.typ": elapsed
#import "../generated/tcf_method.typ": tcf-method as tm
#import "../generated/time_limit_by_class.typ": time-limit

The database holds #dov.n-races races, but two of them are not separate legs. The 2011 Race 28 is the result of the whole 2011 Race Series, the combined times of three races, which the database stores as a race. The results rank the 2023 leg from Lerwick to Arendal twice, once over the whole course and once as a sprint, from the same sailing. This leaves #(dov.n-races - 2) legs, but not every analysis has the data it needs on every leg, so the number of legs differs between the sections, and we state it each time. @fig-elapsed shows how long the races take. Only #elapsed.n-entries finishes have a real elapsed time: another #elapsed.n-time-limit finishers, about a third, were still at sea when they reached the time limit, and the results score them at the limit, so their elapsed time says nothing about their speed. Of the finishers in classes A and B, #time-limit.limit.A% and #time-limit.limit.B% finished at the time limit, against #time-limit.limit.C% and #time-limit.limit.D% in classes C and D, so the real times over-represent the smaller boats. Class B also retires most often, in #time-limit.retired.B% of its entries. To describe the races rather than the entries, we summarise each leg by the median real elapsed time of its finishers, which gives #elapsed.n-legs legs. A typical leg takes #elapsed.median-days days, and 80% of the legs take between #elapsed.p10-days and #elapsed.p90-days days. Only #elapsed.n-over-7-days legs take longer than a week, among them the two ocean crossings of the 2009 Atlantic Challenge; the longest is #elapsed.longest-leg at #elapsed.longest-days days, on which #elapsed.record-vessel sailed the longest single time in the data, #elapsed.record-days days. Since the length of the leg dominates the elapsed time, we can only compare ships within the same leg, which is what the corrected time and the TCF do.

Before computing the TCF (@sec-tcf), we clean the finishes whose corrected time is not the elapsed time multiplied by the TCF: the #tm.n-limit-flagged scored at the time limit, whose corrected time includes the distance still to sail @sti-rules-2025[rule 20.3]; #tm.n-limit-unflagged unflagged time limits, an elapsed time of a whole number of hours shared by several ships of a leg; and the #tm.n-rescored finishes of the 2010 Garibaldi regatta, where every ship finished on the same day and the corrected times run from 1.2 to 2.4 times the elapsed time, so STI evidently scored the race some other way. We further leave out #(tm.n-finished - tm.n-limit-flagged - tm.n-limit-unflagged - tm.n-rescored - tm.n-clean) finishes that miss one of the two times or whose corrected / elapsed lies outside 0.3–2.0, which cannot be a TCF. This leaves #tm.n-clean clean finishes. The results print the TCF itself for only #tm.n-printed finishes (#tm.n-events-printed ships in an event), all from the 2025 Tall Ships Races and the 2018 Far East regatta, so we compute nearly all TCFs in this report ourselves.

#figure(
  image("../generated/elapsed_distribution.svg", width: 100%),
  caption: [Duration of the #elapsed.n-legs race legs: the median real elapsed (uncorrected) time of
    each leg's finishers, in one-day bins, with a kernel density estimate and the median. We leave
    out the finishers at the time limit, the rows flagged for review and the legs with fewer than
    #elapsed.min-finishers real times. Where part of a fleet hit the time limit, only its faster
    ships have real times, so that leg's median is on the short side.],
) <fig-elapsed>
