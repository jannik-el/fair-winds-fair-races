// Background section. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov
#import "../generated/fleet_extremes.typ": fleet-extremes as fe, fleet-photos

== The Tall Ships Races

The first Tall Ships Race was held in 1956, when 20 of the world's remaining large sailing ships raced from Torquay to Lisbon @wiki-tall-ships-races. Today Sail Training International (STI) organises the races every year, mostly in European waters, as events of two or more racing legs between host ports, often with a _cruise-in-company_ between them that does not count in the results, and a number of smaller regattas @wiki-tall-ships-races.

The races are run "for the benefit of young people" @sti-rules-2025[rule A.1]#footnote[All the STI rules we cite in this report are taken from the 2025 Racing Rules and Special Regulations @sti-rules-2025. We assume that the same rules applied, with only minor changes, to the earlier events in our data from #dov.first-year onwards.], and in the offshore race categories at least half of those on board must be aged between 15 and 25 @sti-rules-2025[rule A.2]. The fleet therefore mixes large square-rigged training ships, traditional gaff-rigged vessels and modern yachts.

#figure(
  fleet-photos,
  placement: top,
  scope: "parent",
  caption: [The size range of the fleet. Left, the shortest annotated vessel; right, the longest, which also raced in class A against the vessel in the middle, #fe.pair-ratio times shorter. Below each photo: class, rig, length overall, sail area and displacement where known. Photos: #fe.shortest and #fe.pair-small from their #link("https://sailtraininginternational.org/vessel/zryw/")[STI] #link("https://sailtraininginternational.org/vessel/loa/")[vessel pages]\; #fe.longest by Żeglarz (2007), public domain, via #link("https://commons.wikimedia.org/wiki/File:%D0%9A%D1%80%D1%83%D0%B7%D0%B5%D0%BD%D1%88%D1%82%D0%B5%D1%80%D0%BD_Radich.JPG")[Wikimedia Commons].],
) <fig-fleet-extremes>

Even within one class the ships differ widely (@fig-fleet-extremes). In class #fe.pair-class, the #fe.pair-big-rig #fe.pair-big raced in #fe.pair-legs legs against the #fe.pair-small-rig #fe.pair-small, which at #fe.pair-small-loa m is #fe.pair-ratio times shorter. In the #fe.pair-year leg from #fe.pair-leg, #fe.pair-big took #fe.pair-big-hours hours and #fe.pair-small #fe.pair-small-hours hours. With TCFs of #fe.pair-big-tcf and #fe.pair-small-tcf, #fe.pair-ahead also finished ahead on corrected time.

== Terminology <sec-terminology>

Throughout this report, an _event_ is one edition of the Tall Ships Races or one smaller STI regatta, a _leg_ is one individual race between two ports within an event, and an _entry_ is one ship racing in one leg, the unit of most of our data. The results score each entry as finished, or as retired, did not start or disqualified.

*Classes.* Every entry races in one of four classes, defined by rig and size @sti-rules-2025[rules B.1–B.4]:

/ Class A: square-rigged vessels (ship, barque, barquentine, brig or brigantine) over 24 m, and every other vessel over 40 m.
/ Class B: traditional-rigged vessels, whose sail plan is mostly gaff sails.
/ Class C: modern-rigged vessels, whose sail plan is mostly Bermudan sails, without spinnakers.
/ Class D: modern-rigged vessels under 40 m that carry spinnakers or spinnaker-like sails.

A ship can change class between years, for example when its sail plan changes, so the class belongs to the entry rather than to the ship.

*Times and rating.* Each entry has an _elapsed time_, the time the ship actually took from start to finish, and a _corrected time_, which decides the leg:
$ "corrected time" = "TCF" times "elapsed time" $

The TCF comes from STI's _rule of rating_, a secret formula that turns a vessel's measured dimensions and other data into a single factor @sti-rule-of-rating. Every vessel needs a rating certificate stating its TCF, valid for one calendar year @sti-rules-2025[rule 2]. In round terms the slowest ships have a TCF of about 0.5 and the fastest yachts just over 1.0, so a higher TCF means that STI expects the ship to be faster @sti-rule-of-rating.

Every leg has a _time limit_. STI scores a ship that is still at sea when the limit runs out "at sea", and computes its corrected time from the time to the limit and the distance it still had to go @sti-rules-2025[rule 20.3]. For these ships the printed elapsed time is the time limit rather than a sailed time, and corrected time divided by elapsed time is not their TCF. The results rank the ships by corrected time within each class (_position in class_, on which STI awards the prizes) and across the whole fleet (_position overall_).

*Ship attributes.* For each vessel we collected the _LOA_ (length overall, including the bowsprit, whereas STI's rules and class limits use the hull length without it @sti-rules-2025[class notes]), the sail area, beam (the width of the hull of the vessel at it's widest point), draught (the depth of the vessel from waterline to lowest point), the _displacement_ (the mass of the ship, in tonnes), the _gross tonnage_ (GT, a measure of the enclosed volume, not a weight) and the _rig type_ (@tab-annotation). The rig describes how the masts and sails are arranged (@fig-rig-tree): square sails hang across the ship from horizontal yards, fore-and-aft sails run along it, either four-sided with a spar at the top (gaff) or triangular (Bermudan). The rig types range from the full-rigged ship, square-rigged on every mast, to the single-masted sloop.

== Related Work <sec-evaluating-handicaps>

STI emphasize that its rule of rating is not a handicap @sti-rule-of-rating. A handicap derives a boat's "number" (correction coefficient) from the results of actual racing. For example, the Portsmouth Yardstick of the Royal Yachting Association (RYA), sets the number of each boat type from the race results that clubs submit to a national database @rya-py-2025. A rule of rating on the other hand, uses only the vessel's measurements, so a ship that keeps winning does not get a worse TCF for it. Both kinds of system aim at the same outcome, after the correction, no type of boat should keep finishing ahead.

How well a system reaches this, can only be judged from past race results. Nordenstrøm describes the statistics World Sailing uses in @nordenstrom-2002. Outliers are removed, and races whose results have a spread of more than 10%, since a wind shift or a broken sail says nothing about the rating, and then it is tested whether each boat type's achieved performance differs from its handicap by more than 1.96 standard errors.

We take two ideas from this practice. First, we compare each ship's performance on corrected time with what its rating expects (@sec-tcf-ships), and guard the estimates against outlying results (@sec-tcf-slope). As part of this we make a novel contribution, by adding the concordance index from survival analysis @harrell-1982, which measures how well a score ranks outcomes, and the share of the prizes each group of ships wins (@sec-tcf-prizes). As far as we know, no published study evaluates the TCF of the Tall Ships Races, nor uses the concordance index as a metric to evaluate race results.
