// Methodology: an overview of all stages before the details. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov
#import "../generated/annotation_table.typ": n-annotated, n-selected

We summarize our work in five stages (@fig-pipeline).

+ *Collect and clean the results* (@sec-collection). We gather the result PDFs of #dov.n-events events from #dov.first-year to #dov.last-year and extract one row per ship and leg, reading scanned pages with OCR and checking doubtful rows by hand. We merge the vessel spellings into #dov.n-vessels vessels, define the legs, keep the _clean_ finishes whose elapsed time is a sailed time, and read the TCF of every ship from them.
+ *Annotate the vessels* (@sec-annotation). For the #n-selected vessels with five or more entries, annotators collect length, sail area, displacement, rig type and other physical attributes, each value with its source. We fill in missing sail areas and displacements from the length.
+ *Add leg distances and weather* (@sec-legs). We find the course distance of every leg from GPS tracks or from course marks in documents, and the wind and waves on each leg from the ERA5 reanalysis.
+ *Evaluate the TCF* (@sec-tcf-eval). We test whether the TCF orders the ships by speed, whether its scale matches the differences in speed, whether this holds under robust fits, whether it favours a class, rig type or single ship, and whether each group wins its share of the prizes.
+ *Predict elapsed times* (@sec-time-prediction). We predict a ship's elapsed time on a leg from its characteristics and compare the predictions with the TCF.

#let stage(n, title, body) = box(width: 100%, inset: 5pt, radius: 3pt, stroke: 0.6pt + luma(120))[
  #set text(size: 7.5pt, hyphenate: false)
  #set par(justify: false)
  #align(center)[*#n. #title* \ #body]
]
#let arrow = align(horizon + center, text(size: 11pt)[→])

#figure(
  grid(
    columns: (1fr, auto, 1fr, auto, 1fr, auto, 1fr),
    column-gutter: 3pt,
    align: horizon,
    stage(1, [Collect and clean the results], [#dov.n-docs PDFs, #dov.first-year–#dov.last-year \ #dov.n-entries entries, #dov.n-vessels vessels]),
    arrow,
    stage(2, [Annotate the vessels], [#n-annotated vessels \ size, sails, rig]),
    arrow,
    stage(3, [Add leg distances and weather], [#(dov.n-races - 2) legs \ distance, wind, waves]),
    align(horizon + center, text(size: 11pt)[→ \ \ →]),
    stack(spacing: 6pt,
      stage(4, [Evaluate the TCF], [order, scale, ships, prizes]),
      stage(5, [Predict elapsed times], [model against the TCF]),
    ),
  ),
  placement: top,
  scope: "parent",
  caption: [Our five stages. Stages 1–3 build the dataset, on which stages 4 and 5 answer the two research questions.],
) <fig-pipeline>
