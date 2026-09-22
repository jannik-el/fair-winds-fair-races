#set page(paper: "a4", margin: (x: 1.8cm, y: 1.6cm))
#set text(font: "New Computer Modern", size: 9.5pt)
#set par(justify: true, leading: 0.55em)
#show heading: set text(size: 10pt)
#show heading: set block(above: 0.9em, below: 0.45em)

#align(center)[
  #text(14pt, weight: "bold")[Does the handicap sail fair?]
  #v(-0.4em)
  #text(11pt)[A fairness review in 20 years of Tall Ships Races results]
  #v(0.2em)
  #text(9pt)[Data in the Wild · Group *seal-team* · Adam Rosenørn, Cosmin Spânu, Jannik Elsäßer, João Pedro Maia, Martin Andreassen]
  #v(0.2em)
  #text(9pt, style: "italic")[Proposal, 9 October 2026]
]

#v(0.2em)
// Banner: a fore-and-aft rigged schooner and a square-rigger on the same water,
// which is the whole premise of the handicap question. Cropped to a strip with
// fit:"cover" to keep the one-page budget.
#image("../__assets/ships-racing.jpg", width: 100%, height: 5.5cm, fit: "cover")
#v(0.3em)


= Motivation

The Tall Ships Races put vessels that have nothing in common (a 100 m square-rigged
barque and an 12 m ketch) on the same start line, and decide the winner on *corrected
time*: elapsed time rescaled by a handicap rating that Sail Training International assigns
per vessel and per class. The rating formula is not published, and the results exist only
as one PDF per year. Nobody has, as far as we can tell, assembled
them into a dataset. So a basic question about a 70-year-old international event is open:
*is the correction neutral?* We want to know whether the handicap systematically favours
some group of ships (a class, a rig type, a nationality, the host nation's fleet) and,
in the other direction, how much of the rating we can reverse-engineer from the outcomes
it produces. A secondary question is predictive: given ship attributes and conditions on a
leg, can we predict the finishing order at all?

= Data sources

We will integrate five sources of three different types (tabular, free text, images):

- *Race results and prize lists* (`sailonboard.com`), one or two PDFs per event. Already
  scraped: 32 documents, 2004--2014, to be extended to 2026. The results files are tables
  (class, position, elapsed and corrected time, penalties); the prize files are prose.
  A per-page triage says 24 carry a text layer and 8 are scans.
- *Vessel attributes* from Wikipedia articles and the `Tall ship` list: rig, year built,
  length overall, sail area, home port, nationality (semi-structured infoboxes).
- *Vessel images* from Wikimedia Commons, one or more per ship.
- *GPS tracks* from YB Tracking for the 2026 races, giving actual sailed distance and
  speed rather than just a finish stamp.
- *Weather and port geography*: historical wind and sea state along each leg's dates and
  route, joined on geocoded start and finish ports.

= Techniques we anticipate

Scraping and API collection with caching and rate limiting; table extraction with
`pdfplumber`, routed page by page to OCR where a scan sits under a text heading;
*entity resolution* of vessel names across 20 years of inconsistent spelling
(`SØRLANDET` / `SORLANDET`, `Dar Szczecina` / `Szczecina Dar`) into an alias table that is
reviewed by hand rather than fuzzy-matched at query time; a relational SQLite schema in
which every extracted fact carries its source document, page and extraction method, so
results can be re-run with the OCR'd years dropped. *Annotation* enters in three places:
confirming ambiguous name mappings, coding the prize lists into categories, and image labelling
rig types, each double-annotated by two group members with agreement reported.
Then EDA and visualisation, and regression of the correction factor on class, rig,
nationality and host status, with variable importance as the reverse-engineering step.

= Anticipated challenges

*Technical.* Eight of the PDF files are document scans, this will require some finnicky configuration. 
The PDF layout changes across years. Legs are not
comparable (a 15-day transatlantic against a 2-day Baltic hop), so every cross-race
comparison needs normalising. Worst, results are *censored*: in the 2004 first race, 35 of
49 finishers share one of four timestamps, because they were timed out and assigned the
limit. Read naively those are observed finish times and they would poison any regression.
Recorded penalties (engine use, medical assistance) are adjustments outside the handicap
and must be subtracted before the handicap is modelled.

*Ethical and societal.* The main goal of the Tall Ships Races is to bring you people together from different cultures and backgrounds. 
The handicap is created to equalize the playing field for the vessels, and make the competition enjoyable, however the competition 
is also not the main goal of the Tall Ships Races. Reverse engineering the handicap should be done only to confirm our hypothesis
on handicap bias. 
