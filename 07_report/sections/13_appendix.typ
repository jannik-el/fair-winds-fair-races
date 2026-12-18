// Appendix section. Included from report.typ.

#import "../generated/vessel_examples.typ": vessel-examples
#import "tcf_common.typ": te, tx

#figure(
  vessel-examples,
  kind: image,
  caption: [Three annotated vessels, one each from classes A, B and C. "–" means the annotators found no value.],
) <fig-vessel-examples>


#figure(
  image("../../__assets/annotation-app.png", width: 100%),
  caption: [The annotation app. The annotator enters each value with its source URL; they choose the rig
    directly or by answering the decision tree (@fig-rig-tree).],
) <fig-app>

#figure(
  image("../generated/tcf_eval_slope_robust.svg", width: 100%),
  caption: [Calibration slope under the robust variants of @sec-tcf-slope, with 95% intervals (event bootstrap for the median-based fits, clustered by event otherwise; none for the censored fit). Dashed: exact correction.],
) <fig-tcf-eval-slope-robust>
