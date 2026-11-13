// Data section. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov, data-overview-rows, data-overview-total

We use the same terms as the introduction: an _event_ is one race, i.e. an edition of the Tall Ships Races or a smaller regatta, a _leg_ is one individual race within an event (which the results number as Race 1, Race 2, ...), and an _entry_ is one ship racing in one leg.

We collected all results from the result PDFs that STI publishes, scraping them from the sailonboard.com prize archive and STI's own website. In total we collected #dov.n-docs documents, covering #dov.n-events events from #dov.first-year to #dov.last-year. For 2013 only a prize list exists, so that year has no results.

The PDFs were not uniform. Most had a text layer that we could read directly, but some were scanned images, so we checked each page and processed the scanned ones using OCR (_optical character recognition_, specifically RapidOCR). A parser then extracted one row per entry. Because the OCR output was noisy (for example "Z" read for "2"), the parser flagged the rows it could not repair for review instead of guessing them. We then checked the flagged rows by hand against the page, confirming #dov.n-checked and correcting #dov.n-corrected, so no entry is still flagged.

The results often spell the same vessel differently across years, so we merged all spellings into one vessel, automatically where the names matched and by hand otherwise. This gave #dov.n-vessels vessels, the pool for the annotation step. #dov.n-racing-vessels of them have results, and #dov.n-prize-only appears only in the 2023 prize list. @tab-vessels gives an overview by class.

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
  caption: [Vessels in the results by class (the class a vessel raced in most often). We split the
    entries by whether we read them from the PDF text layer or by OCR. "?" is no class printed. OCR includes the rows corrected by hand. The table leaves out the #dov.n-prize-only vessel that appears only in the 2023 prize list.],
) <tab-vessels>

== Participation

 Following the data extraction we compile all results in the following figures. 
 In @fig-class-competitors we show the total participants for each event distributed by class, and the proportion of vessels which finished in at least one leg of the event.

#import "../generated/class_competitors.typ": competitors
#import "../generated/vessel_events.typ": vessel-events

We have results for #competitors.n-events events: #competitors.n-main editions of The Tall Ships Races and #competitors.n-other smaller regattas. Before 2020 the main events drew up to #competitors.main-before-max vessels (#competitors.biggest); 2011 shows only 24 because we have the results of just one of its legs. Since 2022 the fleets have been smaller, #competitors.main-since-min to #competitors.main-since-max vessels, and the smaller regattas drew #competitors.other-min to #competitors.other-max each. In the main events the classes are fairly balanced (A #competitors.share-main.A%, B #competitors.share-main.B%, C #competitors.share-main.C%, D #competitors.share-main.D% of the vessels), while the smaller regattas lean towards the large ships (A and B together #(competitors.share-other.A + competitors.share-other.B)%). Most vessels finish: in the median event #competitors.fin-median% of the fleet finished at least one leg, the lowest share being #competitors.fin-min% in #competitors.fin-min-event, and in #competitors.fin-all events every vessel finished.

The fleet consists of a small core of regular participants and many one-off participants (@fig-vessel-events). Of the #vessel-events.n vessels, #vessel-events.n-one (#vessel-events.pct-one%) took part in a single event only, while #vessel-events.n-ten-plus took part in ten or more; #vessel-events.top-vessel did so most often, in #vessel-events.top-events events and #vessel-events.top-races legs. This is why the annotation concentrates on the vessels with at least five entries. 

#figure(
  image("../generated/class_competitors.svg", width: 100%),
  caption: [Competing vessels per class at every event. We count each vessel once per event, in
    the class it raced in most often there; "?" is no class printed. The number after a bar is the
    event's total; the black tick marks the vessels that finished at least one leg, and "% fin." their share of the fleet. We label the main Tall Ships Races by year alone.],
) <fig-class-competitors>

#figure(
  image("../generated/vessel_events.svg", width: 100%),
  caption: [Number of events each of the #vessel-events.n vessels took part in. A vessel counts
    for an event when it entered at least one of its legs, whether it finished or not. Logarithmic count axis.],
) <fig-vessel-events>

== Race Times and the Time Correction Factor <sec-race-times>

#import "../generated/elapsed_distribution.typ": elapsed
#import "../generated/tcf_method.typ": tcf-method as tm
#import "../generated/time_limit_by_class.typ": time-limit

The results score #dov.n-races legs, but two of them are not separate legs: the 2011 Race 28 combines the times of three legs, and the results rank the 2023 leg from Lerwick to Arendal twice, over the whole course and as a sprint. This leaves #(dov.n-races - 2) legs. About a third of the finishers (#elapsed.n-time-limit) were still at sea at the time limit, so their elapsed time says nothing about their speed. The large ships hit the limit more often: #time-limit.limit.A% and #time-limit.limit.B% of the finishers in classes A and B, against #time-limit.limit.C% and #time-limit.limit.D% in classes C and D. @fig-elapsed shows how long the legs take, based on the #elapsed.n-entries real elapsed times. A typical leg takes #elapsed.median-days days, and 80% of the legs take between #elapsed.p10-days and #elapsed.p90-days days. Since the length of the leg dominates the elapsed time, we can only compare ships within the same leg, which is what the TCF does.

For the TCF (@sec-tcf) we only keep _clean_ finishes, where the corrected time is the elapsed time multiplied by the TCF. We therefore leave out the finishes at the time limit, #tm.n-limit-flagged flagged and #tm.n-limit-unflagged unflagged (a whole number of hours shared by several ships of a leg), the #tm.n-rescored finishes of the 2010 Garibaldi regatta, which STI scored some other way, and #(tm.n-finished - tm.n-limit-flagged - tm.n-limit-unflagged - tm.n-rescored - tm.n-clean) finishes with a missing time or a corrected / elapsed outside 0.3–2.0. This leaves #tm.n-clean clean finishes. The results print the TCF for only #tm.n-printed finishes, so we compute nearly all TCFs ourselves.

#figure(
  image("../generated/elapsed_distribution.svg", width: 100%),
  caption: [Duration of the #elapsed.n-legs legs, as the median real elapsed time of each
    leg's finishers. We leave out the finishes at the time limit and legs with fewer than
    #elapsed.min-finishers real times.],
) <fig-elapsed>
