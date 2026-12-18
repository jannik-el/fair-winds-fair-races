// Annotation section. Included from report.typ.
#import "../generated/annotation_stats.typ": annotation-stats as ann
#import "../generated/data_overview.typ": data-overview as dov

In order to establish a dataset to perform our analyses, we created a annotation task to collect and annotate data on each vessels characteristics. 

It was necessary to do this, due to the lack of one source of information for each vessel's characteristics. Even when a source did exist (such as wikipedia, STI website, or the vessels home page), multiple sources often conflicted with one another. 
The cause is that sources often describe a vessel inaccurately. For example, STI's website often gives a vessel's waterline length as its "length", while many other sources use the length overall (LOA) as a vessel's "length".
Where such inconsistencies existed, we asked the annotators to use their judgement to establish which characteristics were true (larger of the two length variables is within reason the length over all and not the water line length).

The appendix shows a screenshot of the annotation app, #ref(<fig-app>). 
It also included a decision tree style questioning on the rigging type. We defined the major rig types before the annotation, based on expert knowledge of which types play a significant role. To allow annotators with zero domain expertise to annotate, the questionaire made simple questions which each had a response. We show this tree in #ref(<fig-rig-tree>). 

#import "../generated/annotation_table.typ": annotation-table, n-annotated, n-selected

For the data annotation, we selected #n-selected vessels from the total pool of #dov.n-vessels vessels, collected during the data scraping step of downloading all the result information. We selected these vessels because they had 5 or more entries.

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


We split the pool evenly between the #ann.n-annotators annotators, so one person annotated each vessel. We drew the class A and B vessels first, with the same number of them in every annotator's share, since far more data is available for these classes than for the rest. For each vessel the app pre-filled the values found while scraping, and the annotator had to check every value against a source and enter that source's URL. The #ann.n-values values of the latest annotations come from #ann.n-domains different websites. Wikipedia, in several languages, provides #ann.pct-wikipedia% of them; the rest come from charter sites such as Windseeker, the STI vessel pages, and the vessels' own websites. #ann.n-notes annotations carry a free-text note, mostly about conflicting sources or how the annotator decided a rig. The annotators used the rig tree for #ann.n-tree vessels, and accepted its suggestion for #ann.n-tree-accepted of them.

An annotator could skip a vessel when they found no reliable source. Of the #ann.n-saves saves, #ann.n-skips were skips, and the annotators skipped #ann.n-skipped-vessels vessels without ever completing them, mostly class C and D yachts for which they could verify no sail area or LOA. Saving a vessel again adds a new version, and the annotators revised #ann.n-revised vessels this way; we use the latest version.

The annotation changed the scraped data considerably. Of the #ann.n-loa-prefilled vessels with a pre-filled length, #ann.n-loa-changed got a different LOA, #ann.n-loa-longer of them a longer one. The median change was an increase of #ann.loa-median-increase%, and the largest #ann.loa-max-increase%. The pre-filled length was mostly STI's "hull length", which leaves out the bowsprit and, for some vessels, may be closer to the waterline length. The annotators' rule of taking the larger length gives the full length of the vessel, including the bowsprit, which is the LOA we use throughout.

// Because no vessel was annotated twice, we cannot measure agreement between annotators. The required source for every value makes each value traceable, and the review notebook flags values that disagree with the scraped ones or look implausible, but a second, independent annotation of a sample of vessels would be needed to measure how consistent the annotators are.

#figure(
  image("../../05_annotation/rig-tree.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Decision tree annotators follow to assign a rig type. Every question also offers "I can't tell", which is
    omitted here.],
) <fig-rig-tree>
