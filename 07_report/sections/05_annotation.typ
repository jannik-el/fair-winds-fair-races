// Stage 2: annotating the vessels. Included from report.typ.

#import "../generated/annotation_stats.typ": annotation-stats as ann
#import "../generated/data_overview.typ": data-overview as dov
#import "../generated/annotation_table.typ": annotation-table, n-annotated, n-selected
#import "../generated/tcf_method.typ": tcf-method as tm
#import "../generated/scaling_fits.typ": fit-sail-area, fit-displacement, fit-gt

The results name the ships but say nothing about them. The second stage collects the physical characteristics of the vessels, which the TCF evaluation and the time prediction both need.

== Approach

=== Why We Annotated by Hand

No single source gives the characteristics of every vessel, and where several sources exist, they often disagree. Sources also use the same words for different things: STI's website, for example, often gives a vessel's hull or waterline length as its "length", while most other sources give the length overall (LOA). We therefore collected the characteristics by hand, checking every value against a source.

=== Selecting the Vessels

Most vessels took part in only one or two events (@fig-vessel-events), so we selected the #n-selected vessels with five or more entries, out of the #dov.n-vessels vessels in the results. These are the regular participants that make up the core of the fleet.

=== The Annotation App

We built an annotation app for the task (@fig-app). For each vessel it pre-filled the values found while scraping, and the annotator had to check every value against a source and enter that source's URL. Where sources conflicted, the annotators used their judgement; for the length, they took the larger of the two values, which within reason is the LOA and not the waterline length. For the rig type, the app offered a decision tree (@fig-rig-tree). We defined the major rig types in advance, and the tree asks simple questions about the masts and sails, so that annotators without sailing expertise could still assign a rig. An annotator could skip a vessel when they found no reliable source, and saving a vessel again added a new version, of which we use the latest.

We split the pool evenly between the #ann.n-annotators annotators, so one person annotated each vessel. We drew the class A and B vessels first, with the same number of them in every annotator's share, since far more data is available for these classes than for the rest.

#figure(
  image("../../05_annotation/rig-tree.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Decision tree annotators follow to assign a rig type. Every question also offers "I can't tell", which is
    omitted here.],
) <fig-rig-tree>

=== Filling in Missing Values

For many vessels no public source gives the sail area or the displacement. Both follow from the size of a ship: the longer the ship, the more sail it carries. We therefore estimate them from the LOA, which we have for every annotated vessel, with a power law fitted across all annotated vessels regardless of rig or class. We do not use the gross tonnage to fill in values, since we know it for less than half of the annotated vessels (@tab-annotation).

== Findings

=== Coverage

We annotated #n-annotated of the #n-selected selected vessels. The annotators skipped #ann.n-skipped-vessels vessels for which they found no reliable source, and did not reach the remaining #(n-selected - n-annotated - ann.n-skipped-vessels). @tab-annotation shows, per class, how many of the annotated vessels have a value for each characteristic. The app required LOA, rig and an image, so these are complete. It also asked for the sail area, but the annotators saved a few vessels without it where no source gave one. The annotators found beam and draught for most vessels. Gross tonnage is mostly available for the large class A ships, and almost never for the smaller class C and D yachts. The most common rigs are #ann.rig-1 (#ann.rig-1-n), #ann.rig-2 (#ann.rig-2-n) and #ann.rig-3 (#ann.rig-3-n) (@fig-rigs). @fig-vessel-examples in the appendix shows three annotated vessels.

#figure(
  text(size: 8.5pt, annotation-table),
  caption: [Annotation results by class. "Count" is the number of vessels chosen
    for annotation per class, and "Annotated" the share of them with an annotation. Below it, the
    share of annotated vessels with a value for each characteristic, using the latest annotation
    per vessel. Rig type and image are complete for all #n-annotated and not shown.],
) <tab-annotation>

#figure(
  image("../generated/rig_distribution.svg", width: 100%),
  caption: [Rig types of the #n-annotated annotated vessels.],
) <fig-rigs>

=== Sources and Revisions

The #ann.n-values values of the latest annotations come from #ann.n-domains different websites. Wikipedia, in several languages, provides #ann.pct-wikipedia% of them; the rest come from charter sites such as Windseeker, the STI vessel pages, and the vessels' own websites. #ann.n-notes annotations carry a free-text note, mostly about conflicting sources or how the annotator decided a rig. The annotators used the rig tree for #ann.n-tree vessels, and accepted its suggestion for #ann.n-tree-accepted of them.

Of the #ann.n-saves saves, #ann.n-skips were skips, and the annotators skipped #ann.n-skipped-vessels vessels without ever completing them, mostly class C and D yachts for which they could verify no sail area or LOA. The annotators revised #ann.n-revised vessels by saving them again.

=== Changes to the Scraped Data

The annotation changed the scraped data considerably. Of the #ann.n-loa-prefilled vessels with a pre-filled length, #ann.n-loa-changed got a different LOA, #ann.n-loa-longer of them a longer one. The median change was an increase of #ann.loa-median-increase%, and the largest #ann.loa-max-increase%. The pre-filled length was mostly STI's "hull length", which leaves out the bowsprit and, for some vessels, may be closer to the waterline length. The annotators' rule of taking the larger length gives the full length of the vessel, including the bowsprit, which is the LOA we use throughout.

=== Fitted Relations

We plot the power-law fits in @fig-scaling-fits. The gross tonnage follows the displacement closely, which supports the fits. The fits are close: sail area grows with LOA#super[#fit-sail-area.b] (95% CI of the exponent #fit-sail-area.b-lo–#fit-sail-area.b-hi, $R^2 = #fit-sail-area.r2$), displacement with LOA#super[#fit-displacement.b] (#fit-displacement.b-lo–#fit-displacement.b-hi, $R^2 = #fit-displacement.r2$), and gross tonnage with displacement#super[#fit-gt.b] ($R^2 = #fit-gt.r2$). The 95% prediction band holds #fit-sail-area.covered of #fit-sail-area.n vessels for sail area and #fit-displacement.covered of #fit-displacement.n for displacement.

The fits also show how far apart the ships lie. Across the annotated fleet, sail area spans a factor of #ann.sail-ratio and displacement a factor of #ann.disp-ratio, while the TCF spans only #tm.lowest-tcf to #tm.highest-tcf (@sec-tcf). The rule of rating has to map these physical differences onto a narrow scale.

#figure(
  image("../generated/scaling_fits.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Power-law fits used to fill in missing values, on log–log axes. The band is the 95%
    prediction band, the dashed line the slope of geometrically similar ships.],
) <fig-scaling-fits>

=== Annotation Quality <sec-annotation-quality>

*TODO (plan).* How we ensured and checked the quality of the annotations. One person annotated each vessel, so there is no inter-annotator agreement. To cover:
- the source URL required for every value, and the revisions;
- conflicting sources and how the annotators resolved them;
- possibly a second annotation of a sample of vessels to measure agreement;
- the data points we changed after the annotation, in three correction pull requests: \#8 removed a placeholder sail area for Moosk (999 m², source "not.available"), \#16 dropped Maybe's unsourced 680 m² sail area after checking the source.
