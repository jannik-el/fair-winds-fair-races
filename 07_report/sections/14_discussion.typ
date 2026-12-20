// Discussion section, with the limitations of every stage. Included from report.typ.
#import "tcf_common.typ": te, tx
#import "tp_common.typ": tp
#import "../generated/time_limit_legs.typ": time-limit-legs as tl

== Handicap or Rating

STI stresses that the TCF is a rating and not a handicap @sti-rule-of-rating. It comes from a ship's measurements, not from its results, so a ship that keeps winning does not get a worse TCF for it (@sec-evaluating-handicaps). Our evaluation, however, judges the TCF by exactly those results. We concede that this works against the idea of a rating. The results mix the rating with the crew, the sail handling and the weather, which a rating deliberately leaves out. A rating could therefore rate every ship's potential correctly and still look over-corrected on the water, if the training crews of the large ships rarely reach that potential.

We argue we still need the results however, because they are the only evidence of how fast the ships actually sail. The measurements and the formula are secret, and the true potential of a ship is not observable, so an outside evaluation has nothing else to test the rating against. Our main fix also keeps the TCF a rating. Rescaling with a single slope for the whole fleet keeps the order of the ratings and does not reward or penalise any ship for its own results, and we estimate the slope without the event being corrected. The ship effects are different. They measure each ship against its own results, which is what a handicap does, so we report them as a pattern to investigate and do not propose to adjust single ratings by them.

== The TCF Ranks Vessels Well, but Scales Corrections Badly

The TCF is a good correction factor. It ranks the ships by speed far better than chance ($C("elapsed") = #te.c-elapsed$), and better than our model built from public characteristics. What it gets wrong is the size of the correction: a ship rated 10% faster is only about #te.speedup% faster on the water, so the correction overshoots and the ship with the lower TCF finishes ahead in two of every three pairs. Because the order is right and only the scale is wrong, the fix is small. Raising every TCF to the power #te.b-neg keeps the order of the ratings and brings $C("corrected")$ from #te.c-official to #te.c-recal, close to fair. The fix is not small for the results, however. It would change the class winner in #te.pct-class-winner% of the class results. Since STI keeps the rule secret, we cannot say why the scale is too wide. One possible reason is that a rule built on measurements rates what a hull and sail plan can do, while a large training ship sailed by trainees, with cautious sail handling, may rarely reach that potential. Our tests rule out the weather as an explanation, but not the length of the leg, on which the over-correction could grow slightly.

== Winners and Losers

The over-correction favours the ships with a low TCF, which are the traditional ships of classes A and B. For the gaff and topsail rigs this explains their whole advantage on corrected time, while the square-riggers keep about #te.rig-square-tcf% beyond it, and the three most favoured single ships are large square-riggers. The prize shares show this clearly, over #tx.n-prize-legs legs the class D yachts won #tx.wins-D leg in the whole fleet, against #tx.wins-exp-D expected from their share of the entries. Since STI awards its prizes within each class, where the over-correction is weaker ($C("corrected") = #te.c-e$ against #te.c-f between classes), the class results are fairer than the overall ranking, but still tilted.

Whether this tilt is a flaw depends on what STI wants from the rule. The races exist for sail training, and the large square-riggers carry the largest crews, in some cases more than 80 trainees @sti-rules-2025[rule A.2.1], so a rule that keeps them competitive may serve STI's purpose even if it is not neutral between ships. The square-riggers do not share the advantage equally, however. Once the over-correction is removed, their advantages range from −#tx.square-min% to +#tx.square-max%, and #tx.n-square-neg of the #tx.n-square we can estimate have none at all (@fig-tcf-eval-ships-rig). A rule that favoured the large training ships on purpose would favour them as a group, so this spread makes a deliberate tilt hard to argue. We found no statement from STI that the rule is meant to do this, and a deliberate tilt would sit uneasily with STI's description of the TCF as a measure of speed.

== Change Over Time

The legs since 2022 are closer to fair. Within leg and class the slope is #te.b-era4 (#te.b-era4-lo to #te.b-era4-hi) for 2022–25, against between #te.b-era1 and #te.b-era2 in the earlier periods, and the median slope of the single legs moved from #te.b-median-early to #te.b-median-late. This suggests that STI changed the rule of rating after the break in 2020–21, but rests on only #te.n-legs-late legs, and STI does not publish changes to the rule, so we cannot confirm it.

== Dependance on Public Data

With only the class, length, displacement and rig, our model ranks the ships nearly as well as the TCF ($C = #tp.c-best$ against #tp.c-tcf) and over-corrects much less ($C("corrected") = #tp.model-corr$). Adding the rig type to the TCF improves its ranking further, in #tp.tcf-rig-better% of the splits, which points to the rig as the part of the rule most worth revisiting. More generally, a secret rule can still be audited from its outcomes: the results STI publishes were enough to measure the scale of the correction, and the same tests could check any future change to the rule.

== Ethics

The Tall Ships Races are not run for the racing competition alone. STI runs them "for the benefit of young people" @sti-rules-2025[rule A.1], and most of those on board are trainees, many at sea for the first time. The race gives the voyage a purpose, and a fair rating gives every crew a reason to sail well, whether they are on a large square-rigger or a small yacht. Our work fits this goal. We do not ask whether the races should be competitive, but whether the competition STI already runs gives every vessel a fair chance.

Under the current rule, the outcome of a leg depends partly on which kind of ship a crew happens to sail on. The class D yachts win far fewer legs than their share of the fleet, and the trainees on them have a smaller chance of a prize before they leave port. Correcting the scale of the TCF would bring the corrected times of different ships closer together, so that more legs are decided by how well a crew sails rather than by its ship. Closer margins make a race more exciting on every vessel, and give the trainees on all of them a real chance to win. Competition is ultimately meant to be fun, and it is most fun when the result is open.

The results are public, but scattered over PDFs, and we collected them only to evaluate the rule. We name individual vessels, and the ship effects label some of them as favoured or disfavoured. An advantage includes the crew, so it is not proof that a ship is mis-rated, and we report it as a pattern in the results, not as a judgement on any ship or crew. Fair results are also only one of STI's goals, and a change to the rule should not come at the cost of the large training ships, which carry the most trainees.

== Limitations

*OCR Errors* OCR errors can remain in the rows the parser did not flag, and the scraped results do not record penalties. Penalties raise a ship's corrected time without changing its speed, which pulls the corrected-time results slightly towards over-correction, although this would affect only a few ships.

*Annotation.* One person annotated each vessel, so we cannot measure agreement between annotators (@sec-annotation-quality), and the annotation covers only the vessels with at least five entries.

*Weather.* The weather at two points is a coarse measure of what a fleet sailed through, especially on the longer legs, where the two points miss the conditions in the middle of the leg. Furthermore, we estimated the points from the ports and did not take them from the course marks of @sec-leg-distances, so on legs that end at sea they can lie some distance from where the leg actually finished.

*TCF evaluation.* The weather limits above also apply to the test of the conditions. The rig regression covers only the annotated vessels, and rig and TCF go closely together, so the remaining square-rig advantage is an estimate with a wide interval. A ship's advantage mixes its rating with its crew, since a well-sailed ship also finishes ahead, so the ship effects cannot show that a ship is mis-rated. The prize shares use the full official ranking, including the ships scored at sea, whose corrected time STI computes from the distance still to go @sti-rules-2025[rule 20.3], so they also reflect that scoring rule and not the TCF alone.

*Time prediction.* We fit the model only on the ships that finished before the time limit, which are mostly the faster ones, and on the annotated vessels, so the scores are for this part of the fleet. Furthermore, we split the vessels into folds at random, not by time, so the model can learn from later events than the one it predicts, while STI has to set the TCF in advance. The comparison of the TCF with TCF and rig type is therefore a test of what the TCF leaves out, not a claim that we could rate the ships better.

