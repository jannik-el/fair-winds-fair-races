// Our approach: an overview of all stages before the details. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov
#import "../generated/annotation_table.typ": n-annotated, n-selected

Our work has five stages (@fig-pipeline). The first three build the dataset, the last two answer the research questions. Each of the following sections covers one stage: first what we did and why we chose to do it that way (_Methodology_), then what came out of it (_Findings_).

+ *Collect and clean the results* (@sec-collection). We scrape the result PDFs of #dov.n-events events from #dov.first-year to #dov.last-year and extract one row per ship and leg, reading scanned pages with OCR and checking doubtful rows by hand. We merge the vessel spellings into #dov.n-vessels vessels, define the legs, keep the _clean_ finishes whose elapsed time is a sailed time, and read the TCF of every ship from them.
+ *Annotate the vessels* (@sec-annotation). For the #n-selected vessels with five or more entries, annotators collect length, sail area, displacement, rig type and more, each value with its source. We fill in missing sail areas and displacements from the length.
+ *Add leg distances and weather* (@sec-legs). We find the course distance of every leg from GPS tracks or from course marks in documents, and the wind and waves on each leg from the ERA5 reanalysis.
+ *Evaluate the TCF* (@sec-tcf-eval). We test whether the TCF orders the ships by speed, whether its scale matches the differences in speed, whether this holds under robust fits, whether it favours a class, rig type or single ship, and whether each group wins its share of the prizes.
+ *Predict elapsed times* (@sec-time-prediction). We predict a ship's elapsed time on a leg from its characteristics and compare the predictions with the TCF.

#let stage(title, body) = box(width: 100%, inset: 5pt, radius: 3pt, stroke: 0.6pt + luma(120))[
  #set text(size: 7.5pt)
  #align(center)[*#title* \ #body]
]
#let arrow = align(horizon + center, text(size: 11pt)[→])

#figure(
  grid(
    columns: (1fr, auto, 1fr, auto, 1fr, auto, 1fr, auto, 1fr),
    column-gutter: 3pt,
    align: horizon,
    stage([Result PDFs], [#dov.n-docs documents \ #dov.first-year–#dov.last-year]),
    arrow,
    stage([Results table], [#dov.n-entries entries \ #dov.n-vessels vessels]),
    arrow,
    stage([Annotated vessels], [#n-annotated vessels \ size, sails, rig]),
    arrow,
    stage([Legs], [#(dov.n-races - 2) legs \ distance, weather]),
    arrow,
    stage([Analysis], [TCF evaluation \ time prediction]),
  ),
  placement: top,
  scope: "parent",
  caption: [Our pipeline. Each box is the output of one stage and the input of the next.],
) <fig-pipeline>
