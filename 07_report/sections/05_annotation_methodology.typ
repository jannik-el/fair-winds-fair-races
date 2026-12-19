// Stage 2: annotating the vessels, methodology. Included from report.typ.

#import "../generated/annotation_stats.typ": annotation-stats as ann
#import "../generated/annotation_table.typ": n-selected

== Vessel Annotation <sec-annotation>

The results name the ships but say nothing about them. The second stage collects the physical characteristics of the vessels, which the TCF evaluation and the time prediction both need.

No single source gives the characteristics of every vessel, and where several exist they often disagree, so we collected them by hand, checking every value against a source. We selected the #n-selected vessels with five or more entries, the regular participants that make up the core of the fleet, and split them evenly between the #ann.n-annotators annotators, so one person annotated each vessel. We drew the class A and B vessels first, so that every share held the same number of them, since far more data is available for these classes than for the rest.

A purpose-built app (@fig-app in the appendix) pre-filled the values found while scraping, and the annotator checked each value against a source and entered its URL. Where sources conflicted, the annotators used their judgement, and for the length they took the larger value (@sec-annotation-loa) (this is due to differing definitions on LOA, see @sec-terminology). For the rig type, a decision tree of simple questions about the masts and sails (@fig-rig-tree in the appendix) let annotators without sailing expertise assign a rig. An annotator could skip a vessel without a reliable source, and saving a vessel again added a new version, of which we use the latest.

*Filling in missing values.* For many vessels no public source gives the sail area or the displacement. Both follow from the size of a ship, so we estimate them from the LOA, which we have for every annotated vessel, with a power law fitted across all annotated vessels regardless of rig or class. We do not use the gross tonnage to fill in values, since we know it for less than half of the vessels.
