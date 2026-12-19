// Stage 1: collecting and cleaning the results, results. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov, data-overview-rows, data-overview-total
#import "../generated/class_competitors.typ": competitors
#import "../generated/vessel_events.typ": vessel-events
#import "../generated/elapsed_distribution.typ": elapsed
#import "../generated/tcf_method.typ": tcf-method as tm
#import "../generated/time_limit_by_class.typ": time-limit

== Collected Data <sec-collection-results>

=== Entries and Vessels

The merged results hold #dov.n-vessels vessels, the pool for the annotation (@sec-annotation). #dov.n-racing-vessels of them have results, and #dov.n-prize-only appears only in the 2023 prize list. Of the flagged rows, we confirmed #dov.n-checked and corrected #dov.n-corrected. #dov.n-entries-ocr of the #dov.n-entries entries come from OCR (@tab-vessels).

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

=== Participation

We have results for #competitors.n-events events, #competitors.n-main editions of The Tall Ships Races and #competitors.n-other smaller regattas (@fig-class-competitors in the appendix). The main events drew up to #competitors.main-before-max vessels before 2020 and #competitors.main-since-min to #competitors.main-since-max since 2022. The fleet has a small core of regular participants: #vessel-events.pct-one% of the #vessel-events.n vessels took part in a single event only, while #vessel-events.n-ten-plus took part in ten or more (@fig-vessel-events in the appendix). This is why the vessel physical attribute annotation concentrates on the vessels with at least five entries.

=== Race Times

About a third of the finishers (#elapsed.n-time-limit) were still at sea when the time limit fell. This happened more often to the large ships, with #time-limit.limit.A% and #time-limit.limit.B% in classes A and B, against #time-limit.limit.C% and #time-limit.limit.D% in classes C and D. A typical leg takes #elapsed.median-days days (@fig-elapsed in the appendix). Because the length of a leg largely decides the elapsed time, we compare each ship only with others on the same leg, as the TCF does.

Of the #tm.n-finished finishes, #tm.n-clean are clean. Most of the others ended at the time limit, #(tm.n-limit-flagged + tm.n-limit-unflagged) in all, of which the results flag #tm.n-limit-flagged. The rest are the #tm.n-rescored finishes of the Garibaldi regatta and #(tm.n-finished - tm.n-limit-flagged - tm.n-limit-unflagged - tm.n-rescored - tm.n-clean) with a missing or implausible time. The results print the TCF for only #tm.n-printed finishes, so we compute nearly all TCFs ourselves.

=== The TCFs

In total we gathered #tm.n-events TCFs, one per ship and event (a _ship-event_), #tm.n-events-printed printed and #tm.n-events-computed computed (@fig-tcf-method in the appendix). Where both exist, the computed factor matches the printed one within #tm.tol-pct% for #tm.n-both-agree of #tm.n-both finishes, and #tm.n-events-one of the #tm.n-events-multi ships with several clean finishes in an event have the same factor on every leg.

The TCFs differ clearly by class (@fig-tcf-class), with medians of #tm.class-median.A for class A, #tm.class-median.B for B, #tm.class-median.C for C and #tm.class-median.D for D. Class B, not class A, has the lowest factors, so size alone does not make a ship fast in the eyes of the rating.

#figure(
  image("../generated/tcf_class.svg", width: 100%),
  caption: [Distribution of the TCF per class, one per ship and event, as kernel density estimates
    (A #tm.class-n.A, B #tm.class-n.B, C #tm.class-n.C, D #tm.class-n.D, each in the class the
    ship raced in most in that event); the dashed line is each class's median.
    #tm.n-over-1-3 values above 1.3 lie outside the plotted range.],
) <fig-tcf-class>
