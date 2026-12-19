// Discussion section, with the limitations of every stage. Included from report.typ.
#import "tcf_common.typ": te, tx
#import "tp_common.typ": tp
#import "../generated/time_limit_legs.typ": time-limit-legs as tl

== The Scale, Not the Order

The TCF does most of its job. It ranks the ships by speed far better than chance ($C("elapsed") = #te.c-elapsed$), and better than our model built from public characteristics. What it gets wrong is the size of the correction: a ship rated 10% faster is only about #te.speedup% faster on the water, so the correction overshoots and the ship with the lower TCF finishes ahead in two of every three pairs. Because the order is right and only the scale is wrong, the fix is small. Raising every TCF to the power #te.b-neg keeps the order of the ratings and brings $C("corrected")$ from #te.c-official to #te.c-recal, close to fair. The fix is not small for the results, however: it would change the class winner in #te.pct-class-winner% of the class results. Since STI keeps the rule secret, we cannot say why the scale is too wide. One possible reason is that a rule built on measurements rates what a hull and sail plan can do, while a large training ship sailed by trainees, with cautious sail handling, may rarely reach that potential. Our tests rule out the weather as an explanation, but not the length of the leg, on which the over-correction grows slightly.

== Who Gains

The over-correction favours the ships with a low TCF, which are the traditional ships of classes A and B. For the gaff and topsail rigs this explains their whole advantage on corrected time, while the square-riggers keep about #te.rig-square-tcf% beyond it, and the three most favoured single ships are large square-riggers. The prize shares show what this means on the water: over #tx.n-prize-legs legs the class D yachts won #tx.wins-D leg in the whole fleet, against #tx.wins-exp-D expected from their share of the entries. Since STI awards its prizes within each class, where the over-correction is weaker ($C("corrected") = #te.c-e$ against #te.c-f between classes), the class results are fairer than the overall ranking, but still tilted.

Whether this tilt is a flaw depends on what STI wants from the rule. The races exist for sail training, and the large square-riggers carry the largest crews, in some cases more than 80 trainees @sti-rules-2025[rule A.2.1], so a rule that keeps them competitive may serve STI's purpose even if it is not neutral between ships. We found no statement from STI that the rule is meant to do this, and a deliberate tilt would sit uneasily with STI's description of the TCF as a measure of speed. If it is intended, publishing it would let the yacht crews know what they compete against.

== Change Over Time

The legs since 2022 are closer to fair. Within leg and class the slope is #te.b-era4 (#te.b-era4-lo to #te.b-era4-hi) for 2022–25, against between #te.b-era1 and #te.b-era2 in the earlier periods, and the median slope of the single legs moved from #te.b-median-early to #te.b-median-late. This suggests that STI changed the rule of rating after the break in 2020–21, but rests on only #te.n-legs-late legs, and STI does not publish changes to the rule, so we cannot confirm it.

== What Public Data Can Show

With only the class, length, displacement and rig, our model ranks the ships nearly as well as the TCF ($C = #tp.c-best$ against #tp.c-tcf) and over-corrects much less ($C("corrected") = #tp.model-corr$). Adding the rig type to the TCF improves its ranking further, in #tp.tcf-rig-better% of the splits, which points to the rig as the part of the rule most worth revisiting. More generally, a secret rule can still be audited from its outcomes: the results STI publishes were enough to measure the scale of the correction, and the same tests could check any future change to the rule.

== Why So Many Ships Stop at the Time Limit

A third of the finishers (#tl.n-limit of #tl.n-finishers, #tl.pct-limit%) were still at sea when the time limit fell and were scored from their distance to go @sti-rules-2025[rule 20.3]. This is a property of the legs more than of the ships. Only #tl.n-legs-limit of the #tl.n-legs legs used the time limit at all, #tl.n-legs-half scored at least half of their finishers at it, and in #tl.n-legs-whole legs no ship crossed the line in time, so all #tl.n-whole-finishers of their finishers were scored at sea. Light wind is one cause: on the legs below the median leg-mean wind of #tl.wind-median kn, #tl.pct-light% of the finishers stopped at the limit, against #tl.pct-windy% on the windier legs (Spearman $rho = #tl.rho-wind$, $p #tl.p-wind$, #tl.n-legs-wind legs). The other is how tight the limit is. Dividing the course distance by the time limit gives the average speed a ship needs to finish in time, a median of #tl.req-median kn (#tl.req-lo to #tl.req-hi kn) over the #tl.n-legs-req legs that used the limit, close to the #tl.clean-kn-median kn that the ships finishing in time actually sailed. The higher this speed, the more ships stop ($rho = #tl.rho-req$, $p #tl.p-req$), while the course distance alone makes no difference ($rho = #tl.rho-dist$, $p #tl.p-dist$).

The limits are tight because the fleet has to reach the next host port in time for its festival, and the Race Committee can bring a limit forward during a race @sti-rules-2025[rule 20.1], so a leg with light wind ends with much of the fleet at sea. We cannot see from the results how each limit was set. The share has fallen from #tl.pct-era1% in 2004–19 to #tl.pct-era2% since 2022, when only #tl.legs-limit-era2 of #tl.legs-era2 legs used the limit. For our analysis this matters in two ways. Censoring keeps the stopped ships in the concordance as the slower ship of each pair (@sec-tcf-censoring), but the calibration slope uses only the clean finishes, which on the legs with many stopped ships are the faster part of the fleet. And on the legs scored entirely at sea, the official results rank the ships by STI's distance-to-go formula, not by any finish.

== Ethics

The results are public, but scattered over PDFs, and we collected them only to evaluate the rule. We name individual vessels, and the ship effects label some of them as favoured or disfavoured. An advantage includes the crew, so it is not proof that a ship is mis-rated, and we report it as a pattern in the results, not as a judgement on any ship or crew. The rating formula is secret, so we can only evaluate its outcomes, not its reasoning. Finally, the races are sail training events, and fair results are only one of STI's goals.

== Limitations

*Collecting the results.* OCR errors can remain in the rows the parser did not flag, and the scraped results do not record penalties. Penalties raise a ship's corrected time without changing its speed, which pulls the corrected-time results slightly towards over-correction, although this would affect only a few ships.

*Annotation.* One person annotated each vessel, so we cannot measure agreement between annotators (@sec-annotation-quality), and the annotation covers only the vessels with at least five entries.

*Weather.* The weather at two points is a coarse measure of what a fleet sailed through, especially on the longer legs, where the two points miss the conditions in the middle of the leg. Furthermore, we estimated the points from the ports and did not take them from the course marks of @sec-leg-distances, so on legs that end at sea they can lie some distance from where the leg actually finished.

*TCF evaluation.* The weather limits above also apply to the test of the conditions. The rig regression covers only the annotated vessels, and rig and TCF go closely together, so the remaining square-rig advantage is an estimate with a wide interval. A ship's advantage mixes its rating with its crew, since a well-sailed ship also finishes ahead, so the ship effects cannot show that a ship is mis-rated. The prize shares use the full official ranking, including the ships scored at sea, whose corrected time STI computes from the distance still to go @sti-rules-2025[rule 20.3], so they also reflect that scoring rule and not the TCF alone.

*Time prediction.* We fit the model only on the ships that finished before the time limit, which are mostly the faster ones, and on the annotated vessels, so the scores are for this part of the fleet. Furthermore, we split the vessels into folds at random, not by time, so the model can learn from later events than the one it predicts, while STI has to set the TCF in advance. The comparison of the TCF with TCF and rig type is therefore a test of what the TCF leaves out, not a claim that we could rate the ships better.

