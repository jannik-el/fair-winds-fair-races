// Methods section. Included from report.typ.
#import "../generated/tcf_method.typ": tcf-method as tm
#import "../generated/annotation_stats.typ": annotation-stats as ann
#import "../generated/scaling_fits.typ": fit-sail-area, fit-displacement, fit-gt

 == Missing Ship Characteristics

 For many of the ship characteristics, no public source gives a value. Therefore, we sought to establish an estimation method for each characteristic from the others, since many characteristics follow from the physical dimensions of the ship. In other words, the longer the ship, the more sail area.
 Using the LOA (which we have for all annotated vessels), we use a power-law fit to estimate a vessel's sail area and displacement, regardless of the vessel's rig type or class. The gross tonnage follows the displacement closely, which supports the fits, but we know it for less than half of the annotated vessels (@tab-annotation), so we do not use it to fill in values. We plot the power-law fits in @fig-scaling-fits. The fits are close: sail area grows with LOA#super[#fit-sail-area.b] (95% CI of the exponent #fit-sail-area.b-lo–#fit-sail-area.b-hi, $R^2 = #fit-sail-area.r2$), displacement with LOA#super[#fit-displacement.b] (#fit-displacement.b-lo–#fit-displacement.b-hi, $R^2 = #fit-displacement.r2$), and gross tonnage with displacement#super[#fit-gt.b] ($R^2 = #fit-gt.r2$). The 95% prediction band holds #fit-sail-area.covered of #fit-sail-area.n vessels for sail area and #fit-displacement.covered of #fit-displacement.n for displacement.

The fits also show how far apart the ships lie. Across the annotated fleet, sail area spans a factor of #ann.sail-ratio and displacement a factor of #ann.disp-ratio, while the TCF spans only #tm.lowest-tcf to #tm.highest-tcf (@sec-tcf). The rule of rating has to map these physical differences onto a narrow scale.


== Computing TCF and Performance Metrics <sec-tcf>

Since STI applies the TCF as corrected time $=$ TCF $times$ elapsed time @sti-rules-2025[rule 20.2], the factor corrected / elapsed of every clean finish (see @sec-race-times) is the ship's TCF. A ship sails all legs of an event on one rating certificate @sti-rules-2025[rule 2], so we take one TCF per ship and event: the printed TCF where there is one, and otherwise the ship's lowest clean factor in that event, since penalties can only add time. This gives #tm.n-events TCFs, one per ship and event (a _ship-event_), #tm.n-events-printed printed and #tm.n-events-computed computed (@fig-tcf-method). Where both exist, the computed factor matches the printed one within #tm.tol-pct% for #tm.n-both-agree of #tm.n-both finishes, and #tm.n-events-one of the #tm.n-events-multi ships with several clean finishes in an event have the same factor on every leg.

#figure(
  image("../generated/tcf_method.svg", width: 100%),
  caption: [Distribution of the TCF, one per ship and event, stacked by whether the results print
    it or we compute it from the elapsed and corrected times. The line is a kernel density
    estimate of all of them, scaled to ship-events per bin, and the dashed line their mean
    (#tm.mean). We name the lowest and highest TCF, and draw the #tm.n-computed-out computed value outside
    the axis in the edge bin.],
) <fig-tcf-method>

#figure(
  image("../generated/scaling_fits.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Power-law fits used to fill in missing values, on log–log axes. The band is the 95%
    prediction band, the dashed line the slope of geometrically similar ships.],
) <fig-scaling-fits>

The TCFs differ clearly by class (@fig-tcf-class), with medians of #tm.class-median.A for class A, #tm.class-median.B for B, #tm.class-median.C for C and #tm.class-median.D for D. The order is not that of the classes: class B, not class A, has the lowest factors. Size alone does not make a ship fast: the long square-riggers of class A are rated faster than the smaller gaff-rigged ships of class B, so the rating has to weigh rig and hull together, not length alone.

#figure(
  image("../generated/tcf_class.svg", width: 100%),
  caption: [Distribution of the TCF per class, one per ship and event, as kernel density estimates
    (A #tm.class-n.A, B #tm.class-n.B, C #tm.class-n.C, D #tm.class-n.D, each in the class the
    ship raced in most in that event); the dashed line is each class's median.
    #tm.n-over-1-3 values above 1.3 lie outside the plotted range.],
) <fig-tcf-class>



