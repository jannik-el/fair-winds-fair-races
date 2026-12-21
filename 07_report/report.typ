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
  #text(9pt)[MSc Data Science · IT University of Copenhagen · 21st December 2026]

  #v(0.4em)
  #block(width: 85%)[
    #set par(justify: true)
    #set align(left)
    *Abstract.* The Tall Ships Races put starkly different sailing vessels head to head in one race, from #ann.loa-min m yachts to #ann.loa-max m square-riggers. In order to level the playing field, they rank them on corrected time, the elapsed race time multiplied by a secret time correction factor (TCF). Our work evaluated if it does so succesfully, and fairly. We data scraped the results of #dov.n-events events from #dov.first-year to #dov.last-year (#dov.n-entries entries) and annotated the characteristics of #n-annotated vessels. As a novel contribution, we evaluate the race results using the concordance index from survival analysis, which treats the third of the finishes stopped at the time limit as censored rather than dropping them. We conclude the TCF does its main job well. It ranks the ships by speed far better than chance ($C = #te.c-elapsed$), and a model we built from the vessels' characteristics could not rank them better. However, we also find that the TCF over-corrects, since its scale is about twice as wide as the differences in vessel speeds. As a result, on corrected time the lower-rated TCF ships finish ahead in two of every three pairs ($C = #te.c-corrected$, where 0.5 is fair). This greatly impacts results. Over #tx.n-prize-legs legs, the class D yachts won #tx.wins-D, where their share of the entries would give about #tx.wins-exp-D. A single rescaling of the TCF, which keeps the order of the ratings, brings the results close to fair ($C = #te.c-recal$), but would reshuffle the results within the classes: the class winner would change in #te.pct-class-winner% of the #te.n-class-groups class results, and the class podium in #te.pct-class-podium%. We therefore recommend that STI rescale the TCF, and consider taking the rig type into account, which improves the ranking further. The TCF is a sound rating whose scale, once corrected, could make the races even fairer for every crew.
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
  #text(7.5pt)[Report for the course _Data in the Wild_, group _seal-team_. \ Corresponding author: Jannik Elsäßer, #link("mailto:jannik.elsaesser@gmail.com")[jannik.elsaesser\@gmail.com]. \ Code and data: #link("https://github.com/jannik-el/fair-winds-fair-races")[github.com/jannik-el/fair-winds-fair-races].]
]

= Introduction
#include "sections/01_introduction.typ"

= Background
#include "sections/02_background.typ"

= Methodology <sec-methodology>
#include "sections/03_methodology.typ"

#include "sections/04_collection_methodology.typ"

#include "sections/05_annotation_methodology.typ"

#include "sections/06_legs_methodology.typ"

#include "sections/07_tcf_eval_methodology.typ"

#include "sections/08_prediction_methodology.typ"

= Results <sec-results>
#include "sections/09_collection_results.typ"

#include "sections/10_annotation_results.typ"

#include "sections/11_legs_results.typ"

#include "sections/12_tcf_eval_results.typ"

#include "sections/13_prediction_results.typ"

= Discussion
#include "sections/14_discussion.typ"

= Conclusion
#include "sections/15_conclusion.typ"

#bibliography("refs.bib", title: "References", style: "ieee")

= Appendix
#include "sections/16_appendix.typ"
