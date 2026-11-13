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
#set math.equation(numbering: "(1)")

// Title block spans both columns: a parent-scoped float sits above the column flow.
#place(top + center, scope: "parent", float: true)[
  #text(14pt, weight: "bold")[Does the handicap sail fair?]
  #v(-0.4em)
  #text(11pt)[A fairness review in 20 years of Tall Ships Races results]
  #v(0.2em)
  #text(9pt)[Data in the Wild · Group *seal-team* · Adam Rosenørn, Cosmin Spânu, Jannik Elsäßer, João Pedro Maia, Martin Andreassen]
  #v(0.2em)
  #text(9pt, style: "italic")[Draft 1.0. November 2026]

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
#include "sections/introduction.typ"

= Data
#include "sections/data.typ"

#include "sections/leg_distances.typ"

#include "sections/weather.typ"

= Annotation
#include "sections/annotation.typ"

#include "sections/annotation_quality.typ"

= Methods
#include "sections/methods.typ"

Entity resolution, schema, models.
#include "sections/tcf_methods.typ"

#include "sections/time_prediction_methods.typ"

= Results
#include "sections/results.typ"

#include "sections/tcf_results.typ"

#include "sections/time_prediction_results.typ"


= Discussion
#include "sections/discussion.typ"

= Conclusion
#include "sections/conclusion.typ"

#bibliography("refs.bib", title: "References", style: "ieee")

= Appendix
#include "sections/appendix.typ"
