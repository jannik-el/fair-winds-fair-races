// Annotation section. Included from report.typ.
#import "../generated/annotation_stats.typ": annotation-stats as ann
#import "../generated/data_overview.typ": data-overview as dov

In order to establish a dataset to perform our analyses, we created a annotation task to collect and annotate data on each vessels characteristics. 

It was necessary to do this, due to the lack of one source of information for each vessel's characteristics. Even when a source did exist (such as wikipedia, STI website, or the vessels home page), multiple sources often conflicted with one another. 
This is caused by inaccurate information often being used to describe a vessel. For example, STI's website will often use a vessel's water line length and denote such as "length", while in many other cases, length over all (LOA) is used to describe a vessels "length".
In these scenarios were inconsistencies existed, annotators were asked to use their judgement to establish which characterstics were true (larger of the two length variables is within reason the length over all and not the water line length).

A screenshot of the annotation app is found in the appendix, #ref(<fig-app>). 
It also included a decision tree style questioning on the rigging type. The major rigging types were classified prior to annotation, based on expert knowledge on which types play a significant role. To allow annotators with zero domain expertise to annotate, the questionaire made simple questions which each had a response. We show this tree in #ref(<fig-rig-tree>). 

#import "../generated/annotation_table.typ": annotation-table, n-annotated, n-selected

For the data annotation, we selected #n-selected vessels from the total pool of #dov.n-vessels vessels, collected during the data scraping step of downloading all the result information. These vessels were selected specifically, because they had 5 or more race entries/results.

At the time of writing, #n-annotated of the #n-selected vessels have been annotated. @tab-annotation shows, per class, how many of them have a value for each characteristic. LOA, rig and an image were required and are complete. Beam and draught are found for most vessels. Gross tonnage is mostly available for the large class A ships, and almost never for the smaller class C and D yachts. The most common rigs are #ann.rig-1 (#ann.rig-1-n), #ann.rig-2 (#ann.rig-2-n) and #ann.rig-3 (#ann.rig-3-n) (@fig-rigs).
#figure(
  text(size: 8.5pt, annotation-table),
  caption: [Annotation results by class. "Count" is the number of vessels chosen
    for annotation per class, and "Annotated" the share of them annotated so far. Below it, the
    share of annotated vessels with a value for each characteristic, using the latest annotation
    per vessel. Rig type and image are complete for all #n-annotated and not shown.],
) <tab-annotation>

#figure(
  image("../generated/rig_distribution.svg", width: 100%),
  caption: [Rig types of the #n-annotated annotated vessels.],
) <fig-rigs>


The pool was split evenly between the #ann.n-annotators annotators, so every vessel was annotated by one person only. Class A and B vessels were drawn first, with the same number of them in every annotator's share. This was due to data being much more available in general, for A and B class vessels, than the rest. For each vessel the app pre-filled the values found while scraping, and the annotator had to check every value against a source and enter that source's URL. The #ann.n-values values of the latest annotations come from #ann.n-domains different websites. Wikipedia, in several languages, provides #ann.pct-wikipedia% of them; the rest come from charter sites such as Windseeker, the STI vessel pages, and the vessels' own websites. #ann.n-notes annotations carry a free-text note, mostly about conflicting sources or how a rig was decided. The rig tree was used for #ann.n-tree vessels, and its suggestion was accepted for #ann.n-tree-accepted of them.

An annotator could skip a vessel when no reliable source was found. Of the #ann.n-saves saves, #ann.n-skips were skips, and #ann.n-skipped-vessels vessels were skipped without ever being completed, mostly class C and D yachts for which no sail area or LOA could be verified. Saving a vessel again adds a new version, and #ann.n-revised vessels were revised this way; the latest version is the one in the database.

The annotation changed the scraped data considerably. Of the #ann.n-loa-prefilled vessels with a pre-filled length, #ann.n-loa-changed got a different LOA, #ann.n-loa-longer of them a longer one. The median change was an increase of #ann.loa-median-increase%, and the largest #ann.loa-max-increase%. The pre-filled length was mostly STI's "hull length", which leaves out the bowsprit and, for some vessels, may be closer to the waterline length. The annotators' rule of taking the larger length gives the full length of the vessel, but for ships with a long bowsprit this is longer than the LOA in STI's rules.

// add a note here on the corrections made 
// Because no vessel was annotated twice, we cannot measure agreement between annotators. The required source for every value makes each value traceable, and the review notebook flags values that disagree with the scraped ones or look implausible, but a second, independent annotation of a sample of vessels would be needed to measure how consistent the annotators are.

#figure(
  image("../../05_annotation/rig-tree.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Decision tree annotators follow to assign a rig type. Every question also offers "I can't tell", which is
    omitted here.],
) <fig-rig-tree>
