// no build date in the PDF, so it only changes when the content does
#set document(date: none)
#set page(paper: "a4", margin: (x: 1.6cm, y: 1.6cm), columns: 2, numbering: "1")
#set columns(gutter: 0.6cm)
#set text(font: "New Computer Modern", size: 9.5pt)
#set par(justify: true, leading: 0.55em)
#set heading(numbering: "1.1")
#show heading: set text(size: 10pt)
#show heading: set block(above: 0.9em, below: 0.45em)
#show figure.caption: set text(size: 8.5pt)
#set figure(gap: 0.5em)

// Title block spans both columns: a parent-scoped float sits above the column flow.
#place(top + center, scope: "parent", float: true)[
  #text(14pt, weight: "bold")[Does the handicap sail fair?]
  #v(-0.4em)
  #text(11pt)[A fairness review in 20 years of Tall Ships Races results]
  #v(0.2em)
  #text(9pt)[Data in the Wild · Group *seal-team* · Adam Rosenørn, Cosmin Spânu, Jannik Elsäßer, João Pedro Maia, Martin Andreassen]
  #v(0.2em)
  #text(9pt, style: "italic")[Final report, DD Month 2026]

  #v(0.4em)
  #block(width: 85%)[
    #set par(justify: true)
    #set align(left)
    *Abstract.* One paragraph: the question, the data we assembled, the method, and the
    headline finding.
  ]
  #v(0.4em)
]

// Full-width figure: use scope: "parent" so it spans both columns.
#figure(
  image("../__assets/ships-racing.jpg", width: 100%, height: 6cm, fit: "cover"),
  placement: top,
  scope: "parent",
  caption: [Full-width figure spanning both columns.],
) <fig-banner>

= Introduction
//TODO Rewrite
The Tall Ships Races put vessels that have nothing in common (a 100 m square-rigged barque and an 12 m ketch) on the same start line, and decide the winner on *corrected time*: elapsed time rescaled by a handicap rating that Sail Training International assigns
per vessel and per class. The rating formula is not published, and the results exist only as one PDF per year. Nobody has, as far as we can tell, assembled them into a dataset. So a basic question about a 70-year-old international event is open: *is the correction neutral?* We want to know whether the handicap systematically favours
some group of ships (a class, a rig type, a nationality, the host nation's fleet) and, in the other direction, how much of the rating we can reverse-engineer from the outcomes
it produces. A secondary question is predictive: given ship attributes and conditions on a leg, can we predict the finishing order at all?

= Data

All race results were collected from the result PDFs published by Sail Training International (STI), scraped from the sailonboard.com prize archive and STI's own website. In total we collected 73 documents, covering 27 events from 2004 to 2025. For 2013 only a prize list exists, so that year has no results.

The PDFs were not uniform. Most had a text layer that could be read directly, but some were scanned images, so each page was checked and the scanned ones were sent to OCR (RapidOCR). A parser then extracted one row per vessel per race. Because the OCR output was noisy (for example "Z" read for "2"), rows the parser could not repair were flagged for review instead of being guessed. 211 of the 2,658 race entries are flagged this way.

The same vessel was often spelled differently across years, so all spellings were merged into one vessel, automatically where the names matched and by hand otherwise. This gave the 514 vessels used in the annotation step. @tab-vessels gives an overview by class.

#figure(
  text(size: 8.5pt, table(
    columns: 5,
    align: (left, right, right, right, right),
    stroke: none,
    table.vline(x: 2, stroke: 0.5pt),
    table.hline(),
    table.header([*Class*], [*Vessels*], [*Entries*], [*Text*], [*OCR*]),
    table.hline(stroke: 0.5pt),
    [A], [89], [820], [564], [256],
    [B], [147], [658], [450], [208],
    [C], [140], [659], [458], [201],
    [D], [129], [513], [391], [122],
    [?], [8], [8], [2], [6],
    table.hline(stroke: 0.5pt),
    [*Total*], [*513*], [*2,658*], [*1,865*], [*793*],
    table.hline(),
  )),
  caption: [Vessels in the results by class (the class a vessel raced in most often). Race entries
    are split by whether they were read from the PDF text layer or by OCR. "?" is no class printed. One vessel that appears only in the 2023 prize list is not counted.],
) <tab-vessels>

== Participation

 Following the data extraction we compile all results in the following figures. 
 In @fig-class-competitors we show the total participants for each race distributed by class, and the proportion of vessels which finished in at least one leg of the race.

#import "generated/class_competitors.typ": competitors
#import "generated/vessel_events.typ": vessel-events

We have results for #competitors.n-events events: #competitors.n-main editions of The Tall Ships Races and #competitors.n-other smaller regattas. Before 2020 the main races drew up to #competitors.main-before-max vessels (#competitors.biggest); 2011 shows only 24 because we have the results of just one of its races. Since 2022 the fleets have been smaller, #competitors.main-since-min to #competitors.main-since-max vessels, and the smaller regattas drew #competitors.other-min to #competitors.other-max each. In the main races the classes are fairly balanced (A #competitors.share-main.A%, B #competitors.share-main.B%, C #competitors.share-main.C%, D #competitors.share-main.D% of the vessels), while the smaller regattas lean towards the large ships (A and B together #(competitors.share-other.A + competitors.share-other.B)%). Most vessels complete their race: in the median event #competitors.fin-median% of the fleet finished at least one leg, the lowest share being #competitors.fin-min% in #competitors.fin-min-event, and in #competitors.fin-all events every vessel finished.

The fleet consists of a small core of regular participants and many one-off entrants (@fig-vessel-events). Of the #vessel-events.n vessels, #vessel-events.n-one (#vessel-events.pct-one%) took part in a single event only, while #vessel-events.n-ten-plus took part in ten or more; #vessel-events.top-vessel did so most often, in #vessel-events.top-events events and #vessel-events.top-races races. This is why the annotation concentrates on the vessels with at least five races, and it means that any analysis per vessel, such as how a ship's rating changes over the years, rests on this core.

#figure(
  image("generated/class_competitors.svg", width: 100%),
  caption: [Competing vessels per class at every event. Each vessel is counted once per event, in
    the class it raced in most often there; "?" is no class printed. The number after a bar is the
    event's total; the black tick marks the vessels that finished at least one leg, and "% fin." their share of the fleet. The main Tall Ships Races are labelled by year alone.],
) <fig-class-competitors>

#figure(
  image("generated/vessel_events.svg", width: 100%),
  caption: [Number of events each of the #vessel-events.n vessels took part in. A vessel counts
    for an event when it entered at least one of its races, whether it finished or not. Logarithmic count axis.],
) <fig-vessel-events>

== Race Times and the Time Correction Factor

#import "generated/elapsed_distribution.typ": elapsed
#import "generated/tcf_summary.typ": tcf
#import "generated/time_limit_by_class.typ": time-limit

@fig-elapsed shows how long the races take. Only #elapsed.n-entries finishes have a real elapsed time: another #elapsed.n-time-limit finishers, about a third, were still at sea when they exceeded the time limit and were scored at the limit, so their elapsed time says nothing about their speed. Of the finishers in classes A and B, #time-limit.limit.A% and #time-limit.limit.B% were scored at the time limit, against #time-limit.limit.C% and #time-limit.limit.D% in classes C and D (@fig-time-limit), so the real times over-represent the smaller boats. Class B also retires most often, in #time-limit.retired.B% of its entries. To describe the races rather than the entries, each leg is summarised by the median real elapsed time of its finishers, which gives #elapsed.n-legs legs. A typical leg takes #elapsed.median-days days, and 80% of the legs take between #elapsed.p10-days and #elapsed.p90-days days. Only #elapsed.n-over-7-days legs take longer than a week, among them the two ocean crossings of the 2009 Atlantic Challenge; the longest is #elapsed.longest-leg at #elapsed.longest-days days, on which #elapsed.record-vessel sailed the longest single time in the data, #elapsed.record-days days. Since the length of the leg dominates the elapsed time, ships can only be compared within the same leg, which is what the corrected time and the TCF do.

The TCF, the factor that turns a ship's elapsed time into its corrected time, is printed for only #tcf.n-printed entries, all from the 2025 Tall Ships Races and the 2018 Far East regatta. Elsewhere it follows from the two times as corrected time divided by elapsed time, which holds wherever the elapsed time is real: for the #tcf.n-both entries that have both, the two agree for #tcf.n-agree. Together this gives a TCF for #tcf.n-usable entries (#tcf.pct-usable% of finishers), with the same class bias as the real elapsed times. The factors range from #tcf.min to #tcf.max with a median of #tcf.median, and differ clearly by class: the median is #tcf.class-median.A for class A, #tcf.class-median.B for B, #tcf.class-median.C for C and #tcf.class-median.D for D. The order is not that of the classes: class B, not class A, has the lowest factors. @fig-tcf shows the full distribution per class.

#figure(
  image("generated/elapsed_distribution.svg", width: 100%),
  caption: [Duration of the #elapsed.n-legs race legs: the median real elapsed (uncorrected) time of
    each leg's finishers, in one-day bins, with a kernel density estimate and the median. Finishers
    scored at the time limit and rows flagged for review are left out, as are legs with fewer than
    #elapsed.min-finishers real times. Where part of a fleet hit the time limit, only its faster
    ships have real times, so that leg's median is on the short side.],
) <fig-elapsed>

#figure(
  image("generated/time_limit_by_class.svg", width: 100%),
  caption: [Outcome of the race entries per class. A finisher scored at the time limit was still at
    sea when it fell, so its elapsed time is the limit rather than a sailed time. "Other" is did not
    start, disqualified, not classified or unknown. Shares are of all entries of the class (the text
    quotes the time-limit share of finishers only). Entries with no class printed are left out.],
) <fig-time-limit>

#figure(
  image("generated/tcf_distribution.svg", width: 100%),
  caption: [Distribution of the TCF per class, as kernel density estimates over the #tcf.n-usable
    entries with a printed or derived TCF (A #tcf.class-n.A, B #tcf.class-n.B, C #tcf.class-n.C,
    D #tcf.class-n.D); the dashed line is each class's median. #tcf.n-over-1-3 values above 1.3
    lie outside the plotted range.],
) <fig-tcf>

= Annotation

In order to establish a dataset to perform our analyses, we created a annotation task to collect and annotate data on each vessels characteristics. 

It was necessary to do this, due to the lack of one source of information for each vessel's characteristics. Even when a source did exist (such as wikipedia, STI website, or the vessels home page), multiple sources often conflicted with one another. 
This is caused by inaccurate information often being used to describe a vessel. For example, STI's website will often use a vessel's water line length and denote such as "length", while in many other cases, length over all (LOA) is used to describe a vessels "length".
In these scenarios were inconsistencies existed, annotators were asked to use their judgement to establish which characterstics were true (larger of the two length variables is within reason the length over all and not the water line length).

A screenshot of the annotation app is found in the appendix, #ref(<fig-app>). 
It also included a decision tree style questioning on the rigging type. The major rigging types were classified prior to annotation, based on expert knowledge on which types play a significant role. To allow annotators with zero domain expertise to annotate, the questionaire made simple questions which each had a response. We show this tree in #ref(<fig-rig-tree>). 

For the data annotation, we selected 145 vessels from the total pool of 514 vessels, collected during the data scraping step of downloading all the result information. These vessels were selected specifically, because they had 5 or more race entries/results.

At the time of writing, 73 of the 145 vessels have been annotated. @tab-annotation shows, per class, how many of them have a value for each characteristic. LOA, rig and an image were required and are complete. Beam and draught are found for most vessels. Gross tonnage is mostly available for the large class A ships, and almost never for the smaller class C and D yachts. The most common rigs are ketch (17), barque (9) and Bermuda sloop (9) (@fig-rigs).

#import "generated/annotation_table.typ": annotation-table, n-annotated
#figure(
  text(size: 8.5pt, annotation-table),
  caption: [Annotation results by class. "Count" is the number of vessels chosen
    for annotation per class, and "Annotated" the share of them annotated so far. Below it, the
    share of annotated vessels with a value for each characteristic, using the latest annotation
    per vessel. Rig type and image are complete for all #n-annotated and not shown.],
) <tab-annotation>

#figure(
  image("generated/rig_distribution.svg", width: 100%),
  caption: [Rig types of the #n-annotated annotated vessels.],
) <fig-rigs>

// Annotation tasks, guidelines and inter-annotator agreement.

#figure(
  image("../05_annotation/rig-tree.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Decision tree annotators follow to assign a rig type. Leaf colour shows how
    much of the rig is square. Every question also offers "I can't tell", which is
    omitted here.],
) <fig-rig-tree>


= Methods

 == Missing Ship Characteristics

 For many of the ship characteristics, data was not publicly available. Therefore, we sought to establish an estimation method for each characteristic, using other characteristic information, the thinking being many characterstics are based on physical dimensions. In other words, the longer the ship, the more sail area.
 Using the LOA (which we have for all vessels), we use a power-law fit to estimate a vessels sail area and displacement, nevermind the vessels rig type or class. We also estimate a vessels displacement, using it's gross tonnage which we have for most vessels. We plot the power-law fits in @fig-scaling-fits. 

#import "generated/scaling_fits.typ": fit-sail-area, fit-displacement, fit-gt

#figure(
  image("generated/scaling_fits.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Power-law fits used to estimate missing dimensions, on log–log axes, for the annotated
    vessels that have both values. (a) Sail area $prop "LOA"^#fit-sail-area.b$ (95% CI of the
    exponent #fit-sail-area.b-lo–#fit-sail-area.b-hi, $R^2 = #fit-sail-area.r2$). (b) Displacement
    $prop "LOA"^#fit-displacement.b$ (#fit-displacement.b-lo–#fit-displacement.b-hi,
    $R^2 = #fit-displacement.r2$). (c) Gross tonnage $prop "displacement"^#fit-gt.b$
    (#fit-gt.b-lo–#fit-gt.b-hi, $R^2 = #fit-gt.r2$). The band is the 95% confidence band of the
    fit. The dashed reference slope is what geometrically similar ships would follow: $"LOA"^2$
    for an area, $"LOA"^3$ for a weight, and a constant GT/displacement ratio. The vessel
    furthest from each fit is named. Colours as in @fig-rig-tree.],
) <fig-scaling-fits>

== Computing TCF and Performance Metrics



// Entity resolution, schema, models.

= Results

See @fig-banner.

= Discussion

Limitations, censoring, ethical considerations.

= Conclusion

Summary of findings.

// Uncomment once refs.bib exists; cite with @key.
// #bibliography("refs.bib", title: "References", style: "ieee")

= Appendix

#figure(
  image("../__assets/annotation-app.png", width: 100%),
  caption: [The annotation app. Each value is entered with its source URL; the rig is
    chosen directly or by answering the decision tree (@fig-rig-tree).],
) <fig-app>
