// Stage 1: collecting and cleaning the results. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov, data-overview-rows, data-overview-total
#import "../generated/class_competitors.typ": competitors
#import "../generated/vessel_events.typ": vessel-events
#import "../generated/elapsed_distribution.typ": elapsed
#import "../generated/tcf_method.typ": tcf-method as tm
#import "../generated/time_limit_by_class.typ": time-limit

The first stage turns STI's result PDFs into one table with a row per ship and leg, and reads the TCF of every ship from it. Everything later builds on this table.

== Data Collection Methodology

=== Collecting and Extracting the Results

We collected all results from the result PDFs that STI publishes, scraping them from the sailonboard.com prize archive and STI's own website. In total we collected #dov.n-docs documents, covering #dov.n-events events from #dov.first-year to #dov.last-year. For 2013 only a prize list exists, so that year has no results.

The PDFs were not uniform. Most had a text layer that we could read directly, but some were scanned images, so we checked each page and processed the scanned ones using OCR (_optical character recognition_, specifically RapidOCR). A parser then extracted one row per entry. Because the OCR output was noisy (for example "Z" read for "2"), the parser flagged the rows it could not repair for review instead of guessing them. We then checked every flagged row by hand against the page.

The results often spell the same vessel differently across years, so we merged all spellings into one vessel, automatically where the names matched and by hand otherwise.

=== Cleaning the Results <sec-race-times>

The results score #dov.n-races legs, but two of them are not separate legs: the 2011 Race 28 combines the times of three legs, and the results rank the 2023 leg from Lerwick to Arendal twice, over the whole course and as a sprint. This leaves #(dov.n-races - 2) legs. Within a leg, we need finishes whose elapsed time is a real sailed time. For the TCF we keep only _clean_ finishes, where the corrected time is the elapsed time multiplied by the TCF. We therefore leave out the finishes at the time limit, both those the results flag and those they do not (a whole number of hours shared by several ships of a leg), the finishes of the 2010 Garibaldi regatta, which STI scored some other way, and finishes with a missing time or a corrected / elapsed outside 0.3–2.0.

=== The TCF of Each Ship <sec-tcf>

Since STI applies the TCF as corrected time $=$ TCF $times$ elapsed time @sti-rules-2025[rule 20.2], the factor corrected / elapsed of every clean finish (see above) is the ship's TCF. A ship sails all legs of an event on one rating certificate @sti-rules-2025[rule 2], so we take one TCF per ship and event: the printed TCF where there is one, and otherwise the ship's lowest clean factor in that event, since penalties can only add time.

== Data Collection Findings

=== The Dataset

The merged results hold #dov.n-vessels vessels, the pool for the annotation (@sec-annotation). #dov.n-racing-vessels of them have results, and #dov.n-prize-only appears only in the 2023 prize list. Of the flagged rows, we confirmed #dov.n-checked and corrected #dov.n-corrected, so no entry is still flagged. #dov.n-entries-ocr of the #dov.n-entries entries come from OCR (@tab-vessels).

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

We have results for #competitors.n-events events, #competitors.n-main editions of The Tall Ships Races and #competitors.n-other smaller regattas (@fig-class-competitors in the appendix). The main events drew up to #competitors.main-before-max vessels before 2020 and #competitors.main-since-min to #competitors.main-since-max since 2022. The fleet has a small core of regular participants: #vessel-events.pct-one% of the #vessel-events.n vessels took part in a single event only, while #vessel-events.n-ten-plus took part in ten or more (@fig-vessel-events in the appendix). This is why the annotation concentrates on the vessels with at least five entries.

=== Race Times

About a third of the finishers (#elapsed.n-time-limit) were still at sea at the time limit, the large ships more often: #time-limit.limit.A% and #time-limit.limit.B% of the finishers in classes A and B, against #time-limit.limit.C% and #time-limit.limit.D% in classes C and D. A typical leg takes #elapsed.median-days days (@fig-elapsed in the appendix). Since the length of the leg dominates the elapsed time, we compare ships only within a leg, as the TCF does.

This leaves out #tm.n-limit-flagged flagged and #tm.n-limit-unflagged unflagged finishes at the time limit, the #tm.n-rescored Garibaldi finishes and #(tm.n-finished - tm.n-limit-flagged - tm.n-limit-unflagged - tm.n-rescored - tm.n-clean) finishes with a missing or implausible time, so #tm.n-clean clean finishes remain. The results print the TCF for only #tm.n-printed finishes, so we compute nearly all TCFs ourselves.

=== The TCFs

This gives #tm.n-events TCFs, one per ship and event (a _ship-event_), #tm.n-events-printed printed and #tm.n-events-computed computed (@fig-tcf-method in the appendix). Where both exist, the computed factor matches the printed one within #tm.tol-pct% for #tm.n-both-agree of #tm.n-both finishes, and #tm.n-events-one of the #tm.n-events-multi ships with several clean finishes in an event have the same factor on every leg.

The TCFs differ clearly by class (@fig-tcf-class), with medians of #tm.class-median.A for class A, #tm.class-median.B for B, #tm.class-median.C for C and #tm.class-median.D for D. Class B, not class A, has the lowest factors, so size alone does not make a ship fast in the eyes of the rating.

#figure(
  image("../generated/tcf_class.svg", width: 100%),
  caption: [Distribution of the TCF per class, one per ship and event, as kernel density estimates
    (A #tm.class-n.A, B #tm.class-n.B, C #tm.class-n.C, D #tm.class-n.D, each in the class the
    ship raced in most in that event); the dashed line is each class's median.
    #tm.n-over-1-3 values above 1.3 lie outside the plotted range.],
) <fig-tcf-class>
