// Stage 2: annotating the vessels, results. Included from report.typ.

#import "../generated/annotation_stats.typ": annotation-stats as ann
#import "../generated/annotation_table.typ": annotation-table, n-annotated, n-selected
#import "../generated/scaling_fits.typ": fit-sail-area, fit-displacement, fit-gt

== Vessel Annotations <sec-annotation-results>

=== Coverage

We annotated #n-annotated of the #n-selected selected vessels. The annotators skipped #ann.n-skipped-vessels vessels, mostly class C and D yachts for which they could verify no sail area or LOA, and did not reach the remaining #(n-selected - n-annotated - ann.n-skipped-vessels). LOA, rig and image are complete, since the app required them; @tab-annotation shows the coverage of the other characteristics, and @fig-vessel-examples in the appendix three annotated vessels. The most common rigs are #ann.rig-1 (#ann.rig-1-n), #ann.rig-2 (#ann.rig-2-n) and #ann.rig-3 (#ann.rig-3-n). The #ann.n-values values come from #ann.n-domains websites, #ann.pct-wikipedia% of them from Wikipedia in several languages.

#figure(
  text(size: 8.5pt, annotation-table),
  caption: [Annotation results by class. "Count" is the number of vessels chosen
    for annotation per class, and "Annotated" the share of them with an annotation. Below it, the
    share of annotated vessels with a value for each characteristic, using the latest annotation
    per vessel. Rig type and image are complete for all #n-annotated and not shown.],
) <tab-annotation>

=== Length Overall <sec-annotation-loa>

STI's rules define the LOA as the length from the stem to the stern post, without the bowsprit @sti-rules-2025[class notes], which is the length of the hull, and STI's vessel pages list it as "length of hull". Most other sources, including Wikipedia, give the length including the bowsprit, which on a traditional ship can add several metres. The pre-filled lengths mixed the two: #ann.n-loa-sti came from STI and #ann.n-loa-wiki from Wikipedia. Taking the larger value made our LOA consistently the full length. Of the #ann.n-loa-prefilled pre-filled lengths, #ann.n-loa-changed changed and #ann.n-loa-longer of them got longer, by a median of #ann.loa-median-increase% and up to #ann.loa-max-increase%. STI's class limits of 24 m and 40 m refer to the hull length, so they cannot be read directly against our LOA.

=== Fitted Relations

The power-law fits are close (@fig-scaling-fits): sail area grows with LOA#super[#fit-sail-area.b] (95% CI of the exponent #fit-sail-area.b-lo–#fit-sail-area.b-hi, $R^2 = #fit-sail-area.r2$), displacement with LOA#super[#fit-displacement.b] (#fit-displacement.b-lo–#fit-displacement.b-hi, $R^2 = #fit-displacement.r2$). The gross tonnage grows with displacement#super[#fit-gt.b] ($R^2 = #fit-gt.r2$), which supports the displacements. The 95% prediction band holds #fit-sail-area.covered of #fit-sail-area.n vessels for sail area and #fit-displacement.covered of #fit-displacement.n for displacement.

#figure(
  image("../generated/scaling_fits.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Power-law fits used to fill in missing values, on log–log axes. The band is the 95%
    prediction band, the dashed line the slope of geometrically similar ships.],
) <fig-scaling-fits>

=== Annotation Quality <sec-annotation-quality>

One person annotated each vessel, so we cannot measure agreement between annotators. Instead, one author with domain knowledge (J. Elsäßer) reviewed every annotator's pull request before merging it, with a notebook that lists the skipped vessels, the changes between saved versions, values without a source or far from the scraped ones, physically implausible values (which catch unit mix-ups such as feet for metres), rigs that contradict STI's class rules, and the photos. The review led to corrections: we set 25 placeholder values (such as 999) on 17 vessels to missing, removed an unsourced sail area of 680 m² for the gaff ketch Maybe, about twice what comparable ketches carry for their displacement, assigned two rigs saved as "unsure", replaced a photo of the wrong ship, and annotated five skipped vessels from sources found in a second search. After each merge we rebuilt the database from the annotation files, so it always holds the latest annotation of each vessel.
