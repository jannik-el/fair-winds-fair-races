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
The Tall Ships Races put vessels that have nothing in common (a 100 m square-rigged barque and an 12 m ketch) on the same start line, and decide the winner on _corrected time_: elapsed time rescaled by a handicap rating that Sail Training International assigns per vessel and per class. The rating formula is not published, and the results exist only as one PDF per year. Nobody has, as far as we can tell, assembled them into a dataset. So a basic question about a 70-year-old international event is open: *is the correction neutral?* We want to know whether the handicap systematically favours
some group of ships (a class, a rig type, a nationality, the host nation's fleet) and, in the other direction, how much of the rating we can reverse-engineer from the outcomes
it produces. A secondary question is predictive: given ship attributes and conditions on a leg, can we predict the finishing order at all?

== Terminology

The Tall Ships Races are organised by Sail Training International (STI) as yearly events, each a series of races (also called _legs_) between host ports. We define one ship sailing one race as an _entry_, and is the unit of most of our data. A ship is scored either as finished or as retired, did not start or disqualified.

*Classes.* Every entry races in one of four classes, defined by rig and size @sti-rules-2025[rules B.1–B.4]:

/ Class A: square-rigged vessels (ship, barque, barquentine, brig or brigantine) over 24 m, and every other vessel over 40 m.
/ Class B: traditional-rigged vessels, whose sail plan is mostly gaff sails.
/ Class C: modern-rigged vessels, whose sail plan is mostly Bermudan sails, without spinnakers.
/ Class D: modern-rigged vessels under 40 m that carry spinnakers or spinnaker-like sails.

A ship can change class between years, for example when its sail plan changes, so the class belongs to the entry rather than to the ship.

*Times and rating.* Each entry has an _elapsed time_, the time the ship actually took from start to finish, and a _corrected time_, by which the race is decided:
$ "corrected time" = "TCF" times "elapsed time" $

The _time correction factor_ (TCF) comes from STI's _rule of rating_. STI describes it as a formula that turns a vessel's measured dimensions and other data into a single factor @sti-rule-of-rating. According to STI the formula has been refined since the races began and is kept secret. Every vessel needs a rating certificate stating its TCF before it starts, valid for one calendar year @sti-rules-2025[rule 2]. In round terms the slowest ships have a TCF of about 0.5 and the fastest yachts just over 1.0, so a higher TCF means a ship is expected to be faster @sti-rule-of-rating.

STI stresses that a rule of rating is not a handicap @sti-rule-of-rating. A handicap system takes a vessel's recorded performance, its "form", into account and involves human judgement; a rule of rating uses only the vessel's dimensions. A ship that keeps winning therefore does not get a worse TCF for it, which is what makes it meaningful to ask whether the rating treats some groups of ships better than others.

Another unique aspect of the STI races is that every race has a _time limit_. A ship still at sea when it is reached, is scored "at sea": its corrected time is computed from the time to the limit and the distance it still had to go @sti-rules-2025[rule 20.3], so it can still win a prize. For these ships the printed elapsed time is the time limit rather than a sailed time, and corrected time divided by elapsed time is not their TCF. The results rank the finishers by corrected time, within each class (_position in class_, on which prizes are awarded) and across the whole fleet (_position overall_).

*Ship attributes.* The attributes we collected for each vessel (@tab-annotation) are:

/ LOA: length overall, the length of the hull from stem (front of ship including bowsprit) to stern (end of ship). STI's definition excludes the bowsprit @sti-rules-2025[class notes], however we do not.
/ Sail area: the total area of the sails in m².
/ Beam: the greatest width of the hull.
/ Draught: how deep the hull reaches below the waterline.
/ Displacement: the mass of the ship, equal to the mass of water it displaces, in tonnes.
/ Gross tonnage: GT, a measure of the enclosed volume of the ship, used for registration and port fees. Despite the name it is not a weight, so it differs from the displacement.
/ Rig type: how the masts and sails are arranged (@fig-rig-tree). Square sails hang across the ship from horizontal spars (yards); fore-and-aft sails run along it, either four-sided with a spar at the top (gaff) or triangular (Bermudan). The rig types range from the full-rigged ship, square-rigged on every mast, to the single-masted sloop.

= Data

#import "generated/data_overview.typ": data-overview as dov, data-overview-rows, data-overview-total

All race results were collected from the result PDFs published by Sail Training International (STI), scraped from the sailonboard.com prize archive and STI's own website. In total we collected #dov.n-docs documents, covering #dov.n-events events from #dov.first-year to #dov.last-year. For 2013 only a prize list exists, so that year has no results.

The PDFs were not uniform. Most had a text layer that could be read directly, but some were scanned images, so each page was checked and the scanned ones were sent to OCR (RapidOCR). A parser then extracted one row per vessel per race. Because the OCR output was noisy (for example "Z" read for "2"), rows the parser could not repair were flagged for review instead of being guessed. The flagged rows were then checked by hand against the page: #dov.n-checked were confirmed and #dov.n-corrected corrected, so no race entry is left flagged.

The same vessel was often spelled differently across years, so all spellings were merged into one vessel, automatically where the names matched and by hand otherwise. This gave the #dov.n-vessels vessels used in the annotation step. @tab-vessels gives an overview by class.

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
  caption: [Vessels in the results by class (the class a vessel raced in most often). Race entries
    are split by whether they were read from the PDF text layer or by OCR. "?" is no class printed. OCR includes the rows corrected by hand. #dov.n-prize-only vessel that appears only in the 2023 prize list is not counted.],
) <tab-vessels>

== Participation

 Following the data extraction we compile all results in the following figures. 
 In @fig-class-competitors we show the total participants for each race distributed by class, and the proportion of vessels which finished in at least one leg of the race.

#import "generated/class_competitors.typ": competitors
#import "generated/vessel_events.typ": vessel-events

We have results for #competitors.n-events events: #competitors.n-main editions of The Tall Ships Races and #competitors.n-other smaller regattas. Before 2020 the main races drew up to #competitors.main-before-max vessels (#competitors.biggest); 2011 shows only 24 because we have the results of just one of its races. Since 2022 the fleets have been smaller, #competitors.main-since-min to #competitors.main-since-max vessels, and the smaller regattas drew #competitors.other-min to #competitors.other-max each. In the main races the classes are fairly balanced (A #competitors.share-main.A%, B #competitors.share-main.B%, C #competitors.share-main.C%, D #competitors.share-main.D% of the vessels), while the smaller regattas lean towards the large ships (A and B together #(competitors.share-other.A + competitors.share-other.B)%). Most vessels complete their race: in the median event #competitors.fin-median% of the fleet finished at least one leg, the lowest share being #competitors.fin-min% in #competitors.fin-min-event, and in #competitors.fin-all events every vessel finished.

The fleet consists of a small core of regular participants and many one-off entrants (@fig-vessel-events). Of the #vessel-events.n vessels, #vessel-events.n-one (#vessel-events.pct-one%) took part in a single event only, while #vessel-events.n-ten-plus took part in ten or more; #vessel-events.top-vessel did so most often, in #vessel-events.top-events events and #vessel-events.top-races races. This is why the annotation concentrates on the vessels with at least five races. 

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

== Race Times and the Time Correction Factor <sec-race-times>

#import "generated/elapsed_distribution.typ": elapsed
#import "generated/tcf_method.typ": tcf-method as tm
#import "generated/time_limit_by_class.typ": time-limit

@fig-elapsed shows how long the races take. Only #elapsed.n-entries finishes have a real elapsed time: another #elapsed.n-time-limit finishers, about a third, were still at sea when they exceeded the time limit and were scored at the limit, so their elapsed time says nothing about their speed. Of the finishers in classes A and B, #time-limit.limit.A% and #time-limit.limit.B% were scored at the time limit, against #time-limit.limit.C% and #time-limit.limit.D% in classes C and D, so the real times over-represent the smaller boats. Class B also retires most often, in #time-limit.retired.B% of its entries. To describe the races rather than the entries, each leg is summarised by the median real elapsed time of its finishers, which gives #elapsed.n-legs legs. A typical leg takes #elapsed.median-days days, and 80% of the legs take between #elapsed.p10-days and #elapsed.p90-days days. Only #elapsed.n-over-7-days legs take longer than a week, among them the two ocean crossings of the 2009 Atlantic Challenge; the longest is #elapsed.longest-leg at #elapsed.longest-days days, on which #elapsed.record-vessel sailed the longest single time in the data, #elapsed.record-days days. Since the length of the leg dominates the elapsed time, ships can only be compared within the same leg, which is what the corrected time and the TCF do.

Before computing the TCF (@sec-tcf), we clean the finishes whose corrected time is not the elapsed time multiplied by the TCF: the #tm.n-limit-flagged scored at the time limit, whose corrected time includes the distance still to sail @sti-rules-2025[rule 20.3]; #tm.n-limit-unflagged unflagged time limits, an elapsed time of a whole number of hours shared by several ships of a leg; and the #tm.n-rescored finishes of the 2010 Garibaldi regatta, where every ship finished on the same day and the corrected times run from 1.2 to 2.4 times the elapsed time, so the race was evidently scored some other way. This leaves #tm.n-clean clean finishes. The TCF itself is printed for only #tm.n-printed finishes, all from the 2025 Tall Ships Races and the 2018 Far East regatta, so nearly all TCFs in this report are computed.

#figure(
  image("generated/elapsed_distribution.svg", width: 100%),
  caption: [Duration of the #elapsed.n-legs race legs: the median real elapsed (uncorrected) time of
    each leg's finishers, in one-day bins, with a kernel density estimate and the median. Finishers
    scored at the time limit and rows flagged for review are left out, as are legs with fewer than
    #elapsed.min-finishers real times. Where part of a fleet hit the time limit, only its faster
    ships have real times, so that leg's median is on the short side.],
) <fig-elapsed>

= Annotation

In order to establish a dataset to perform our analyses, we created a annotation task to collect and annotate data on each vessels characteristics. 

It was necessary to do this, due to the lack of one source of information for each vessel's characteristics. Even when a source did exist (such as wikipedia, STI website, or the vessels home page), multiple sources often conflicted with one another. 
This is caused by inaccurate information often being used to describe a vessel. For example, STI's website will often use a vessel's water line length and denote such as "length", while in many other cases, length over all (LOA) is used to describe a vessels "length".
In these scenarios were inconsistencies existed, annotators were asked to use their judgement to establish which characterstics were true (larger of the two length variables is within reason the length over all and not the water line length).

A screenshot of the annotation app is found in the appendix, #ref(<fig-app>). 
It also included a decision tree style questioning on the rigging type. The major rigging types were classified prior to annotation, based on expert knowledge on which types play a significant role. To allow annotators with zero domain expertise to annotate, the questionaire made simple questions which each had a response. We show this tree in #ref(<fig-rig-tree>). 

#import "generated/annotation_table.typ": annotation-table, n-annotated, n-selected

For the data annotation, we selected #n-selected vessels from the total pool of #dov.n-vessels vessels, collected during the data scraping step of downloading all the result information. These vessels were selected specifically, because they had 5 or more race entries/results.

At the time of writing, #n-annotated of the #n-selected vessels have been annotated. @tab-annotation shows, per class, how many of them have a value for each characteristic. LOA, rig and an image were required and are complete. Beam and draught are found for most vessels. Gross tonnage is mostly available for the large class A ships, and almost never for the smaller class C and D yachts. The most common rigs are ketch (20), Bermuda sloop (16) and barque (11) (@fig-rigs).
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

#import "generated/annotation_stats.typ": annotation-stats as ann

The pool was split evenly between the #ann.n-annotators annotators, so every vessel was annotated by one person only. Class A and B vessels were drawn first, with the same number of them in every annotator's share. This was due to data being much more available in general, for A and B class vessels, than the rest. For each vessel the app pre-filled the values found while scraping, and the annotator had to check every value against a source and enter that source's URL. The #ann.n-values values of the latest annotations come from #ann.n-domains different websites. Wikipedia, in several languages, provides #ann.pct-wikipedia% of them; the rest come from charter sites such as Windseeker, the STI vessel pages, and the vessels' own websites. #ann.n-notes annotations carry a free-text note, mostly about conflicting sources or how a rig was decided. The rig tree was used for #ann.n-tree vessels, and its suggestion was accepted for #ann.n-tree-accepted of them.

An annotator could skip a vessel when no reliable source was found. Of the #ann.n-saves saves, #ann.n-skips were skips, and #ann.n-skipped-vessels vessels were skipped without ever being completed, mostly class C and D yachts for which no sail area or LOA could be verified. Saving a vessel again adds a new version, and #ann.n-revised vessels were revised this way; the latest version is the one in the database.

The annotation changed the scraped data considerably. Of the #ann.n-loa-prefilled vessels with a pre-filled length, #ann.n-loa-changed got a different LOA, #ann.n-loa-longer of them a longer one. The median change was an increase of #ann.loa-median-increase%, and the largest #ann.loa-max-increase%. The pre-filled length was mostly STI's "hull length", which leaves out the bowsprit and, for some vessels, may be closer to the waterline length. The annotators' rule of taking the larger length gives the full length of the vessel, but for ships with a long bowsprit this is longer than the LOA in STI's rules.

// add a note here on the corrections made 
// Because no vessel was annotated twice, we cannot measure agreement between annotators. The required source for every value makes each value traceable, and the review notebook flags values that disagree with the scraped ones or look implausible, but a second, independent annotation of a sample of vessels would be needed to measure how consistent the annotators are.

#figure(
  image("../05_annotation/rig-tree.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Decision tree annotators follow to assign a rig type. Every question also offers "I can't tell", which is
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
    vessels that have both values. (a) Sail area $prop "LOA"^#fit-sail-area.b$ (95% bootstrap CI of the
    exponent #fit-sail-area.b-lo–#fit-sail-area.b-hi, $R^2 = #fit-sail-area.r2$). (b) Displacement
    $prop "LOA"^#fit-displacement.b$ (#fit-displacement.b-lo–#fit-displacement.b-hi,
    $R^2 = #fit-displacement.r2$). (c) Gross tonnage $prop "displacement"^#fit-gt.b$
    (#fit-gt.b-lo–#fit-gt.b-hi, $R^2 = #fit-gt.r2$). The band is the 95% prediction band for a single vessel, from a bootstrap (vessels resampled
    with replacement, 2,000 refits) that also gives the exponent intervals. It spans a factor of about
    #fit-sail-area.spread, #fit-displacement.spread and #fit-gt.spread either side of the fit in
    (a)–(c) and holds #fit-sail-area.covered of #fit-sail-area.n, #fit-displacement.covered of
    #fit-displacement.n and #fit-gt.covered of #fit-gt.n vessels. The dashed reference slope is what geometrically similar ships would follow: $"LOA"^2$
    for an area, $"LOA"^3$ for a weight, and a constant GT/displacement ratio. The vessel
    furthest from each fit is named, and in (a) also Europa, the one square-rigged ship above the
    band, with about twice the sail area the fit gives for her length. Colours as in @fig-rig-tree.],
) <fig-scaling-fits>

== Computing TCF and Performance Metrics <sec-tcf>

Since STI applies the TCF as corrected time $=$ TCF $times$ elapsed time @sti-rules-2025[rule 20.2], the factor corrected / elapsed of every clean finish (see @sec-race-times) is the ship's TCF. A ship sails all races of an event on one rating certificate @sti-rules-2025[rule 2], so we take one TCF per ship and event: the printed TCF where there is one, and otherwise the ship's lowest clean factor in that event, since penalties can only add time. This gives #tm.n-events TCFs, #tm.n-events-printed printed and #tm.n-events-computed computed (@fig-tcf-method). Where both exist, the computed factor matches the printed one within #tm.tol-pct% for #tm.n-both-agree of #tm.n-both finishes, and #tm.n-events-one of the #tm.n-events-multi ships with several clean finishes in an event have the same factor on every leg.

#figure(
  image("generated/tcf_method.svg", width: 100%),
  caption: [Distribution of the TCF, one per ship and event, stacked by whether it is printed in
    the results or computed from the elapsed and corrected times. The line is a kernel density
    estimate of all of them, scaled to ship-events per bin, and the dashed line their mean
    (#tm.mean). The lowest and highest TCF are named. #tm.n-computed-out computed value outside
    the axis is drawn in the edge bin.],
) <fig-tcf-method>

The TCFs differ clearly by class (@fig-tcf-class), with medians of #tm.class-median.A for class A, #tm.class-median.B for B, #tm.class-median.C for C and #tm.class-median.D for D. The order is not that of the classes: class B, not class A, has the lowest factors.

#figure(
  image("generated/tcf_class.svg", width: 100%),
  caption: [Distribution of the TCF per class, one per ship and event, as kernel density estimates
    (A #tm.class-n.A, B #tm.class-n.B, C #tm.class-n.C, D #tm.class-n.D, each in the class the
    ship raced in most in that event); the dashed line is each class's median.
    #tm.n-over-1-3 values above 1.3 lie outside the plotted range.],
) <fig-tcf-class>



// Entity resolution, schema, models.

= Results

See @fig-banner.

= Discussion

Limitations, censoring, ethical considerations.

= Conclusion

Summary of findings.

#bibliography("refs.bib", title: "References", style: "ieee")

= Appendix

#figure(
  image("../__assets/annotation-app.png", width: 100%),
  caption: [The annotation app. Each value is entered with its source URL; the rig is
    chosen directly or by answering the decision tree (@fig-rig-tree).],
) <fig-app>
