// Background section. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov
#import "../generated/annotation_stats.typ": annotation-stats as ann
#import "../generated/fleet_extremes.typ": fleet-extremes as fe, fleet-photos

== The Tall Ships Races

The first Tall Ships Race was held in 1956, when 20 of the world's remaining large sailing ships raced from Torquay to Lisbon @wiki-tall-ships-races. Its organisers went on to found what is now Sail Training International (STI), an international association of national sail training organisations, which has organised the races since. The Tall Ships Races are held every year, mostly in European waters. A typical edition has two or more racing legs of several hundred nautical miles between host ports, often with a _cruise-in-company_ between them, a passage the fleet sails together but which does not appear in the results @wiki-tall-ships-races. Besides the main Tall Ships Races, STI organises smaller regattas, for example in the Mediterranean, the Black Sea or across the Atlantic, and our data covers these as well.

The races are not primarily a sport. STI's rules state that the Tall Ships Races and regattas "are organised for the benefit of young people" @sti-rules-2025[rule A.1]#footnote[All the STI rules we cite in this report are taken from the 2025 Racing Rules and Special Regulations @sti-rules-2025. We assume that the same rules applied, with only minor changes, to the earlier events in our data from #dov.first-year onwards.], and in the offshore race categories at least half of those on board must be aged between 15 and 25 @sti-rules-2025[rule A.2]. STI calls this _sail training_: education on board a competing vessel in responsibility, resourcefulness, loyalty and team endeavour, and in traditional seamanship @sti-rules-2025[definitions]. The young _trainees_ sail alongside a permanent crew. The fleet therefore mixes very different vessels, from large square-rigged training ships to traditional gaff-rigged vessels and modern yachts, which all sail in the same fleet.

A leg starts from a start line set off the host port. Class A ships get a  _start gate_ (20-minutes or longer), and each ship's start time is taken when it crosses the line @sti-rules-2025[rule 8.9]. From 20 minutes before the start until the finish, the ships may only be driven by the wind on their sails @sti-rules-2025[rule 10.1]. The results then rank the ships by their corrected time (@sec-terminology).

#figure(
  fleet-photos,
  placement: top,
  scope: "parent",
  caption: [The size range of the fleet. Left, the shortest annotated vessel; right, the longest, which also raced in class A against the vessel in the middle, #fe.pair-ratio times shorter. Below each photo: class, rig, length overall, sail area and displacement where known.],
) <fig-fleet-extremes>

What makes the races hard to score fairly is how different these ships are (@fig-fleet-extremes). The shortest annotated vessel, the #fe.shortest-rig #fe.shortest, is #fe.shortest-loa m long, and the longest, the #fe.longest-rig #fe.longest, is #fe.longest-loa m. Across the annotated fleet the sail area differs by a factor of up to #ann.sail-ratio and the displacement by a factor of up to #ann.disp-ratio. Even within one class the differences are large: in class #fe.pair-class, the #fe.pair-big-rig #fe.pair-big raced in #fe.pair-legs legs against the #fe.pair-small-rig #fe.pair-small, which at #fe.pair-small-loa m is #fe.pair-ratio times shorter. In the #fe.pair-year leg from #fe.pair-leg, #fe.pair-big took #fe.pair-big-hours hours and #fe.pair-small #fe.pair-small-hours hours. With TCFs of #fe.pair-big-tcf and #fe.pair-small-tcf, #fe.pair-ahead also finished ahead on corrected time. Making ships like these comparable is the task of the TCF, which we introduce below.

== Terminology <sec-terminology>

STI organises the Tall Ships Races as yearly events. Throughout this report, a race or _event_ is one edition of the Tall Ships Races or one smaller STI regatta, a _leg_ is one individual race between two ports within an event, and an _entry_ is one ship racing in one leg, the unit of most of our data. The results score each entry as finished, or as retired, did not start or disqualified.

*Classes.* Every entry races in one of four classes, defined by rig and size @sti-rules-2025[rules B.1–B.4]:

/ Class A: square-rigged vessels (ship, barque, barquentine, brig or brigantine) over 24 m, and every other vessel over 40 m.
/ Class B: traditional-rigged vessels, whose sail plan is mostly gaff sails.
/ Class C: modern-rigged vessels, whose sail plan is mostly Bermudan sails, without spinnakers.
/ Class D: modern-rigged vessels under 40 m that carry spinnakers or spinnaker-like sails.

A ship can change class between years, for example when its sail plan changes, so the class belongs to the entry rather than to the ship.

*Times and rating.* Each entry has an _elapsed time_, the time the ship actually took from start to finish, and a _corrected time_, which decides the leg:
$ "corrected time" = "TCF" times "elapsed time" $

The TCF comes from STI's _rule of rating_. STI describes it as a formula that turns a vessel's measured dimensions and other data into a single factor @sti-rule-of-rating. According to STI, it has refined the formula since the first event and keeps it secret. Every vessel needs a rating certificate stating its TCF before it starts, valid for one calendar year @sti-rules-2025[rule 2]. According to STI, in round terms the slowest ships have a TCF of about 0.5 and the fastest yachts just over 1.0, so a higher TCF means that STI expects the ship to be faster @sti-rule-of-rating. A few ships in our data lie above this range (@fig-tcf-method). The TCF is thus the single number that has to absorb every physical difference between the ships, from the attributes below to the condition of their hulls and sails.

STI stresses that a rule of rating is not a handicap @sti-rule-of-rating. A handicap system takes a vessel's recorded performance, its "form", into account and involves human judgement; a rule of rating uses only the vessel's dimensions. A ship that keeps winning therefore does not get a worse TCF for it, which is what makes it meaningful to ask whether the rating treats some groups of ships better than others.

Another unique aspect of the STI events is that every leg has a _time limit_. STI scores a ship that is still at sea when the limit runs out "at sea", and computes its corrected time from the time to the limit and the distance it still had to go @sti-rules-2025[rule 20.3], so it can still win a prize. For these ships the printed elapsed time is the time limit rather than a sailed time, and corrected time divided by elapsed time is not their TCF. The results rank the finishers by corrected time, within each class (_position in class_, on which STI awards the prizes) and across the whole fleet (_position overall_).

*Ship attributes.* The attributes we collected for each vessel, the characteristics the TCF has to even out (@tab-annotation), are:

/ LOA: length overall, the full length of the ship from the tip of the bowsprit to the stern. STI's rules leave out the bowsprit @sti-rules-2025[class notes], which gives the length of the hull rather than the length overall, however we use the full length throughout.
/ Sail area: the total area of the sails in m².
/ Beam: the greatest width of the hull.
/ Draught: how deep the hull reaches below the waterline.
/ Displacement: the mass of the ship, equal to the mass of water it displaces, in tonnes.
/ Gross tonnage: GT, a measure of the enclosed volume of the ship, used for registration and port fees. Despite the name it is not a weight, so it differs from the displacement.
/ Rig type: how the masts and sails are arranged (@fig-rig-tree). Square sails hang across the ship from horizontal spars (yards); fore-and-aft sails run along it, either four-sided with a spar at the top (gaff) or triangular (Bermudan). The rig types range from the full-rigged ship, square-rigged on every mast, to the single-masted sloop.

== Evaluating Handicaps <sec-evaluating-handicaps>

Sailing uses two kinds of systems to race different boats against each other. A rule of rating, such as STI's, computes a boat's factor from its measurements (@sec-terminology). A handicap derives it from the results of actual racing: the Portsmouth Yardstick of the Royal Yachting Association (RYA), for example, sets the number of each boat type from the race results that clubs submit to a national database @rya-py-2025. Both aim at the same outcome: after the correction, no type of boat should keep finishing ahead.

How well a system reaches this is judged from race results. Nordenstrøm describes the statistics World Sailing uses @nordenstrom-2002. He first deletes the boats whose result lies far from the rest of their race, in two iterations, and the whole races whose results spread by more than 10%, since a wind shift or a broken sail says nothing about the rating. He then compares each boat type's average performance, expressed as the handicap number it actually achieved, with the number it raced on, and treats the difference as real when it exceeds 1.96 standard errors. For the same reason, the RYA changed the Portsmouth Yardstick in 2025 from the mean to the median corrected time, as the median "is less influenced by a single unusually fast or slow result" @rya-py-2025.

We take two ideas from this practice: comparing each ship's performance on corrected time with what its rating expects (@sec-tcf-ships), and guarding the estimates against single outlying results (@sec-tcf-slope). We add two measures from other fields: the concordance index from survival analysis @harrell-1982, which measures how well a score ranks outcomes (@sec-tcf-eval), and the share of the prizes each group of ships wins (@sec-tcf-prizes). As far as we know, no published study evaluates the TCF of the Tall Ships Races in this way.
