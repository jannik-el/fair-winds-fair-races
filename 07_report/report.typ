// no build date in the PDF, so it only changes when the content does
#set document(date: none)
#set page(paper: "a4", margin: (x: 1.6cm, y: 1.6cm), columns: 2, numbering: "1",
  footer: context [
    #set text(8pt)
    _Fair Winds, Fair Races? A Data-Driven Review of the Tall Ships Races Rating_
    #h(1fr)
    #counter(page).display("1")
  ])
#set columns(gutter: 0.6cm)
#set text(font: "New Computer Modern", size: 9.5pt)
#set par(justify: true, leading: 0.55em)
#set heading(numbering: "1.1")
#show heading: set text(size: 10pt)
#show heading: set block(above: 0.9em, below: 0.45em)
#show figure.caption: set text(size: 8.5pt)
#set figure(gap: 0.5em)
#set math.equation(numbering: "(1)")

// numbers for the abstract
#import "sections/tcf_common.typ": te, tx
#import "sections/tp_common.typ": tp
#import "generated/data_overview.typ": data-overview as dov
#import "generated/annotation_stats.typ": annotation-stats as ann
#import "generated/annotation_table.typ": n-annotated

// Title block spans both columns: a parent-scoped float sits above the column flow.
#place(top + center, scope: "parent", float: true)[
  #text(14pt, weight: "bold")[Fair Winds, Fair Races?]
  #v(-0.4em)
  #text(11pt)[A Data-Driven Review of the Tall Ships Races Rating]
  #v(0.2em)
  #text(9pt)[Adam Rosenørn · Cosmin Spânu · Jannik Elsäßer · João Pedro Maia · Martin Andreassen]
  #v(-0.2em)
  #text(9pt)[MSc Data Science · IT University of Copenhagen]
  #v(0.2em)
  #text(9pt, style: "italic")[Draft 1.0. November 2026]

  #v(0.4em)
  #block(width: 85%)[
    #set par(justify: true)
    #set align(left)
    *Abstract.* The Tall Ships Races put ships from #ann.loa-min m yachts to #ann.loa-max m square-riggers in one fleet and rank them on corrected time, the elapsed time multiplied by a secret time correction factor (TCF) that should level the playing field between them. We evaluate whether it does. We scraped the results of #dov.n-events events from #dov.first-year to #dov.last-year (#dov.n-entries entries) and annotated the characteristics of #n-annotated vessels. The TCF orders the ships by speed well (concordance $C = #te.c-elapsed$), but over-corrects: on corrected time the lower-rated ship finishes ahead in two of every three pairs ($C = #te.c-corrected$), as the TCF scale is about twice as wide as the differences in speed. This shows in who wins: over #tx.n-prize-legs legs, the class D yachts won #tx.wins-D leg against #tx.wins-exp-D expected from their share of the entries. The over-correction holds under robust fits. Rescaling the TCF makes the results close to fair ($C = #te.c-recal$). A model that predicts elapsed time from the annotated characteristics ranks the ships nearly as well as the TCF and over-corrects much less, and shows that the TCF does not fully capture the rig, so we conclude the field is not yet level.
  ]
  #v(0.4em)
]

#figure(
  image("generated/cover.jpg", width: 100%, height: 6cm, fit: "cover"),
  placement: top,
  scope: "parent",
  caption: [The top-sail schooner Wylde Swan and the barque Alexander von Humboldt II racing in the same fleet in the 2026 STI Tallships Race.],
) <fig-banner>

// Journal-style note at the bottom of the first column of the first page.
#place(bottom + left, float: true, clearance: 0.8em)[
  #line(length: 30%, stroke: 0.4pt)
  #v(-0.3em)
  #text(7.5pt)[Report for the course _Data in the Wild_, Group *seal-team*.]
]

= Introduction
#include "sections/01_introduction.typ"

= Background
#include "sections/02_background.typ"

= Our Approach
#include "sections/03_approach.typ"

= Collecting and Cleaning the Results <sec-collection>
#include "sections/04_collection.typ"

= Annotating the Vessels <sec-annotation>
#include "sections/05_annotation.typ"

= Leg Distances and Weather <sec-legs>
#include "sections/06_legs.typ"

= Evaluating the TCF <sec-tcf-eval>
#include "sections/07_tcf_eval_methodology.typ"

#include "sections/08_tcf_eval_findings.typ"

= Predicting Elapsed Time <sec-time-prediction>
#include "sections/09_prediction_methodology.typ"

#include "sections/10_prediction_findings.typ"

= Discussion
#include "sections/11_discussion.typ"

= Conclusion
#include "sections/12_conclusion.typ"

#bibliography("refs.bib", title: "References", style: "ieee")

= Appendix
#include "sections/13_appendix.typ"
