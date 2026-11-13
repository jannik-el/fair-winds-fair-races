// Introduction section. Included from report.typ.

//TODO Rewrite
The Tall Ships Races put vessels that have nothing in common (a 100 m square-rigged barque and an 12 m ketch) on the same start line, and decide the winner on _corrected time_: elapsed time rescaled by a handicap rating that Sail Training International assigns per vessel and per class. STI does not publish the rating formula, and the results exist only as one PDF per year. Nobody has, as far as we can tell, assembled them into a dataset. So a basic question about a 70-year-old international event is open: *is the correction neutral?* We want to know whether the handicap systematically favours
some group of ships (a class, a rig type, a nationality, the host nation's fleet) and, in the other direction, how much of the rating we can reverse-engineer from the outcomes
it produces. A secondary question is predictive: given ship attributes and conditions on a leg, can we predict the finishing order at all?

== Terminology

Sail Training International (STI) organises the Tall Ships Races as yearly events. Throughout this report, a race or _event_ is one edition of the Tall Ships Races or one smaller STI regatta, a _leg_ is one individual race between two ports within an event, and an _entry_ is one ship racing in one leg, the unit of most of our data. The results score each entry as finished, or as retired, did not start or disqualified.

*Classes.* Every entry races in one of four classes, defined by rig and size @sti-rules-2025[rules B.1–B.4]:

/ Class A: square-rigged vessels (ship, barque, barquentine, brig or brigantine) over 24 m, and every other vessel over 40 m.
/ Class B: traditional-rigged vessels, whose sail plan is mostly gaff sails.
/ Class C: modern-rigged vessels, whose sail plan is mostly Bermudan sails, without spinnakers.
/ Class D: modern-rigged vessels under 40 m that carry spinnakers or spinnaker-like sails.

A ship can change class between years, for example when its sail plan changes, so the class belongs to the entry rather than to the ship.

*Times and rating.* Each entry has an _elapsed time_, the time the ship actually took from start to finish, and a _corrected time_, which decides the leg:
$ "corrected time" = "TCF" times "elapsed time" $

The _time correction factor_ (TCF) comes from STI's _rule of rating_. STI describes it as a formula that turns a vessel's measured dimensions and other data into a single factor @sti-rule-of-rating. According to STI, it has refined the formula since the first event and keeps it secret. Every vessel needs a rating certificate stating its TCF before it starts, valid for one calendar year @sti-rules-2025[rule 2]. According to STI, in round terms the slowest ships have a TCF of about 0.5 and the fastest yachts just over 1.0, so a higher TCF means that STI expects the ship to be faster @sti-rule-of-rating. A few ships in our data lie above this range (@fig-tcf-method).

STI stresses that a rule of rating is not a handicap @sti-rule-of-rating. A handicap system takes a vessel's recorded performance, its "form", into account and involves human judgement; a rule of rating uses only the vessel's dimensions. A ship that keeps winning therefore does not get a worse TCF for it, which is what makes it meaningful to ask whether the rating treats some groups of ships better than others.

Another unique aspect of the STI events is that every leg has a _time limit_. STI scores a ship that is still at sea when the limit runs out "at sea", and computes its corrected time from the time to the limit and the distance it still had to go @sti-rules-2025[rule 20.3], so it can still win a prize. For these ships the printed elapsed time is the time limit rather than a sailed time, and corrected time divided by elapsed time is not their TCF. The results rank the finishers by corrected time, within each class (_position in class_, on which STI awards the prizes) and across the whole fleet (_position overall_).

*Ship attributes.* The attributes we collected for each vessel (@tab-annotation) are:

/ LOA: length overall, the full length of the ship from the tip of the bowsprit to the stern. STI's rules leave out the bowsprit @sti-rules-2025[class notes], which gives the length of the hull rather than the length overall, so we use the full length throughout.
/ Sail area: the total area of the sails in m².
/ Beam: the greatest width of the hull.
/ Draught: how deep the hull reaches below the waterline.
/ Displacement: the mass of the ship, equal to the mass of water it displaces, in tonnes.
/ Gross tonnage: GT, a measure of the enclosed volume of the ship, used for registration and port fees. Despite the name it is not a weight, so it differs from the displacement.
/ Rig type: how the masts and sails are arranged (@fig-rig-tree). Square sails hang across the ship from horizontal spars (yards); fore-and-aft sails run along it, either four-sided with a spar at the top (gaff) or triangular (Bermudan). The rig types range from the full-rigged ship, square-rigged on every mast, to the single-masted sloop.
