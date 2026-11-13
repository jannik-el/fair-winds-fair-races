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

= Introduction


The Tall Ships Races put vessels that have nothing in common (a 100 m square-rigged barque and an 12 m ketch) on the same start line, and decide the winner on *corrected time*: elapsed time rescaled by a handicap rating that Sail Training International assigns
per vessel and per class. The rating formula is not published, and the results exist only as one PDF per year. Nobody has, as far as we can tell, assembled them into a dataset. So a basic question about a 70-year-old international event is open: *is the correction neutral?* We want to know whether the handicap systematically favours
some group of ships (a class, a rig type, a nationality, the host nation's fleet) and, in the other direction, how much of the rating we can reverse-engineer from the outcomes
it produces. A secondary question is predictive: given ship attributes and conditions on a leg, can we predict the finishing order at all?

= Data

Sources, collection and parsing.

#include "sections/leg_distances.typ"

#include "sections/weather.typ"

// Full-width figure: use scope: "parent" so it spans both columns.
#figure(
  image("../__assets/ships-racing.jpg", width: 100%, height: 4.5cm, fit: "cover"),
  placement: top,
  scope: "parent",
  caption: [Full-width figure spanning both columns.],
) <fig-banner>

= Annotation

Annotation tasks, guidelines and inter-annotator agreement.

// Column-width table.
#figure(
  table(
    columns: 3,
    stroke: none,
    table.hline(),
    table.header([*Task*], [*Items*], [*Agreement*]),
    table.hline(stroke: 0.5pt),
    [Vessel aliases], [--], [--],
    [Prize categories], [--], [--],
    [Rig types], [--], [--],
    table.hline(),
  ),
  caption: [Column-width table.],
) <tab-agreement>

= Methods

Entity resolution, schema, models.

#include "sections/time_prediction_methods.typ"

= Results

See @fig-banner and @tab-agreement.

#include "sections/time_prediction_results.typ"

= Discussion

Limitations, censoring, ethical considerations.

= Conclusion

Summary of findings.

// Uncomment once refs.bib exists; cite with @key.
// #bibliography("refs.bib", title: "References", style: "ieee")
