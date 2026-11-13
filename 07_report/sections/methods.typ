// Methods section. Included from report.typ.
#import "../generated/tcf_method.typ": tcf-method as tm

 == Missing Ship Characteristics

 For many of the ship characteristics, data was not publicly available. Therefore, we sought to establish an estimation method for each characteristic, using other characteristic information, the thinking being many characterstics are based on physical dimensions. In other words, the longer the ship, the more sail area.
 Using the LOA (which we have for all annotated vessels), we use a power-law fit to estimate a vessel's sail area and displacement, regardless of the vessel's rig type or class. The gross tonnage follows the displacement closely, which supports the fits, but it is known for less than half of the annotated vessels (@tab-annotation), so we do not use it to fill in values. We plot the power-law fits in @fig-scaling-fits. 

#import "../generated/scaling_fits.typ": fit-sail-area, fit-displacement, fit-gt

#figure(
  image("../generated/scaling_fits.svg", width: 100%),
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

Since STI applies the TCF as corrected time $=$ TCF $times$ elapsed time @sti-rules-2025[rule 20.2], the factor corrected / elapsed of every clean finish (see @sec-race-times) is the ship's TCF. A ship sails all races of an event on one rating certificate @sti-rules-2025[rule 2], so we take one TCF per ship and event: the printed TCF where there is one, and otherwise the ship's lowest clean factor in that event, since penalties can only add time. This gives #tm.n-events TCFs, one per ship and event (a _ship-event_), #tm.n-events-printed printed and #tm.n-events-computed computed (@fig-tcf-method). Where both exist, the computed factor matches the printed one within #tm.tol-pct% for #tm.n-both-agree of #tm.n-both finishes, and #tm.n-events-one of the #tm.n-events-multi ships with several clean finishes in an event have the same factor on every leg.

#figure(
  image("../generated/tcf_method.svg", width: 100%),
  caption: [Distribution of the TCF, one per ship and event, stacked by whether it is printed in
    the results or computed from the elapsed and corrected times. The line is a kernel density
    estimate of all of them, scaled to ship-events per bin, and the dashed line their mean
    (#tm.mean). The lowest and highest TCF are named. #tm.n-computed-out computed value outside
    the axis is drawn in the edge bin.],
) <fig-tcf-method>

The TCFs differ clearly by class (@fig-tcf-class), with medians of #tm.class-median.A for class A, #tm.class-median.B for B, #tm.class-median.C for C and #tm.class-median.D for D. The order is not that of the classes: class B, not class A, has the lowest factors.

#figure(
  image("../generated/tcf_class.svg", width: 100%),
  caption: [Distribution of the TCF per class, one per ship and event, as kernel density estimates
    (A #tm.class-n.A, B #tm.class-n.B, C #tm.class-n.C, D #tm.class-n.D, each in the class the
    ship raced in most in that event); the dashed line is each class's median.
    #tm.n-over-1-3 values above 1.3 lie outside the plotted range.],
) <fig-tcf-class>



// Entity resolution, schema, models.
