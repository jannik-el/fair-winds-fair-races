// Stage 4: evaluating the TCF, results. Included from report.typ.
#import "tcf_common.typ": te, tx, xref, xcite

== The TCF Over-Corrects and Gives Slower-Rated Ships More Wins on Corrected Time <sec-tcf-eval-results>

Based on evaluating $C("elapsed") = #te.c-elapsed$ (95% CI #te.c-elapsed-lo–#te.c-elapsed-hi), we find that the TCF orders the ships by speed considerably better than by chance. Against corrected time, however, $C("corrected") = #te.c-corrected$ (#te.c-corrected-lo–#te.c-corrected-hi), which is far below the ideal fair 0.5. In general this means that in about two of every three pairs, the ship with the lower TCF finishes ahead on corrected time. This is also not a bias that comes from only a few legs, #te.n-legs-below of the #te.n-legs-c legs lie below 0.5, holding #te.pct-pairs-below% of all comparable pairs (@fig-tcf-eval-scatter).

#figure(
  image("../generated/tcf_eval_scatter.svg", width: 100%),
  caption: [Concordance of the TCF per leg: with elapsed time (speed ranking, ideal 1) against
    with corrected time (fairness, ideal 0.5). Point area is the number of comparable pairs; the
    cross is the value over all legs combined, which counts every pair of ships once. The green area marks where an ideal TCF would lie, ranking the ships well by speed and leaving no order on corrected time (bounds illustrative). We censor the stopped finishes.],
) <fig-tcf-eval-scatter>

=== Over-Correction is Present across different Dataset Splits and Censoring Configurations

We find that our choices on how to deal with incomplete finishes, do not change our findings (@fig-tcf-eval-robustness in the appendix). Dropping the stopped ships instead of censoring them gives $C("corrected") = #te.c-a$ (#te.c-a-lo–#te.c-a-hi). Counting the retired ships as slower than every finisher, the most favourable assumption for the TCF, gives #te.c-c (#te.c-c-lo–#te.c-c-hi). Within classes, where STI awards the prizes, the over-correction is weaker but still clear, #te.c-e (#te.c-e-lo–#te.c-e-hi) against #te.c-f between classes. The text-layer rows alone give #te.c-d, so the OCR does not drive the result, and leaving out one event at a time keeps $C("corrected")$ between #te.loo-lo and #te.loo-hi. In every variant the 95% interval lies below 0.5.

=== The TCF Corrects About Twice as Much as Needed

Our main finding is that the TCF corrects about twice as much as the differences in speed justify. Using the calibration slope we find that $b = #te.b$ (95% CI #te.b-lo to #te.b-hi), which is much flatter than the exact $-1$ (@fig-tcf-eval-slope-explainer). In practice, a ship rated 10% faster is only about #te.speedup% faster on the water, while the correction assumes 9.1%. Using different fitting methods does not change the conclusion. Within classes the slope is also #te.b-class (#te.b-class-lo to #te.b-class-hi), and the censored regression, which also keeps #te.n-tobit-censored of the stopped ships, gives #te.b-tobit.

#figure(
  image("../generated/tcf_eval_slope_explainer.svg", width: 100%),
  placement: top,
  caption: [The calibration slope. Each grey dot is a clean finish, with log TCF and log elapsed time relative to the average of its leg. An exact TCF ($b = -1$, dashed) would put the ships on the line where a 10% higher TCF means 10% less time. The estimated slope ($b = #te.b$, least squares) is flatter, so high-TCF ships are not as much faster as their TCF assumes, which is over-correction. The thin lines are the alternative estimators of the same slope reported in the text (within classes, censored, least absolute deviations, trimmed, without the widest-spread legs and as the median of the per-leg slopes), which all lie close to it. A steeper slope ($b = -1.5$, illustrative) would be under-correction.],
) <fig-tcf-eval-slope-explainer>

We also find that a few unusual finishes do not drive the slope either (@fig-tcf-eval-slope-robust in the appendix). Least absolute deviations give #tx.b-lad (#tx.b-lad-lo to #tx.b-lad-hi). Trimming the outliers gives #tx.b-trim, leaving out the legs with the widest spread #tx.b-spread, and the median of the per-leg slopes #tx.b-median. All of these are close to #te.b and far from $-1$.

The slope also shows how to fix the scale. Raising every TCF to the power #te.b-neg gives a slope of $-1$. For example, a ship with a TCF of 0.80, racing a ship with 1.00, would then get a TCF of about #te.tcf80-recal. We estimate $b$ without the ship's own event, and the rescaled TCF then raises $C("corrected")$ on the clean finishes from #te.c-official to #te.c-recal, close to the fair 0.5.

This rescaling would change many results. Within a class, the winner changes in #te.pct-class-winner% of the #te.n-class-groups class results with at least three clean finishes, and the top three in #te.pct-class-podium%. The order as a whole stays similar, with a median Kendall's $tau$ of #te.tau-class. In the whole fleet, the winner changes on #te.n-fleet-winner of #te.n-fleet legs.

This over-correction is also found across different legs, classes and years. Of the #te.n-legs-slope legs with at least eight finishers, #te.n-legs-over have a slope between $-1$ and 0 (@fig-tcf-eval-slopes in the appendix). By class (@fig-tcf-eval-groups), the modern yachts of classes D (#te.b-D) and C (#te.b-C) come closest to exact, and the square-riggers and traditional rigs of classes A (#te.b-A) and B (#te.b-B) are furthest from it. Over time, the slope stays between #te.b-era2 and #te.b-era1 until 2019 and only moves clearly in 2022–25, to #te.b-era4 (#te.b-era4-lo to #te.b-era4-hi). The median slope of the single legs shows the same change, #te.b-median-late for the #te.n-legs-late legs since 2022 against #te.b-median-early before. This suggests that STI changed the rule of rating after the 2020–21 break.

#figure(
  image("../generated/tcf_eval_groups.svg", width: 100%),
  caption: [Calibration slope within leg and class, per class (top) and per period (bottom), with
    95% intervals clustered by event. Dashed: exact correction; solid: all classes and years.],
) <fig-tcf-eval-groups>

=== Square-Riggers Are Favoured Beyond Their TCF

We know the rig type for #te.pct-rig% of the clean finishes, which gives #te.n-rig finishes for the regression. Compared with Bermudan rigs on the same leg, square-riggers need about #te.rig-square% less corrected time, and gaff and topsail rigs about #te.rig-gaff% less (@fig-tcf-eval-rig).

Adding log TCF to the model separates the two possible causes. The gaff coefficient then drops to #te.rig-gaff-tcf (#te.rig-gaff-tcf-lo to #te.rig-gaff-tcf-hi), so the whole gaff advantage comes from the over-correction of these ships' low TCFs. Square-riggers keep an advantage of about #te.rig-square-tcf% (#te.rig-square-tcf-lo–#te.rig-square-tcf-hi%), which their TCF does not explain. The length itself has almost no effect once the rig is in the model, with a coefficient of #te.rig-loa on log LOA.

#figure(
  image("../generated/tcf_eval_rig.svg", width: 100%),
  caption: [Effect of rig family (against Bermudan rigs) and log LOA on log corrected time, with a
    fixed effect per leg, without and with log TCF in the model. Negative means favoured; $-0.10$ is
    about 10% less corrected time. 95% intervals clustered by event.],
) <fig-tcf-eval-rig>

=== Some Ships Consistently Beat Their Rating

The sections above compare groups of ships, but STI sets the rating of each ship separately, so a single ship can also be rated too generously or too harshly. Such a ship would finish ahead of, or behind, the fleet on corrected time again and again, across many legs and years. We therefore follow each ship over all its events (@sec-tcf-ships). For every leg we take how far ahead of the leg's average the ship finishes on corrected time, and average this over its events. We call this the ship's _advantage_. An advantage of +10% means that the ship typically finishes 10% ahead of the average corrected time of its leg, and −10% that it finishes 10% behind. A ship with few events has a noisy average, so we shrink each advantage towards zero, more strongly the fewer events the ship has.

We find that ships differ by more than chance explains. Of the #tx.n-ships ships with at least #tx.ship-min-events events, #tx.n-sig-raw have an advantage whose 95% interval excludes zero, where we would expect about #tx.n-sig-expected by chance alone if no ship had a real advantage. After we remove the noise of the single races, the advantages still differ between ships with a standard deviation $tau$ of #tx.tau-raw% of the corrected time.

Part of this comes from the over-correction. A ship with a low TCF gains from the too-wide scale in every race, so it shows an advantage even if its rating is otherwise right. To separate the two, we compare each ship with what the fitted calibration slope predicts for its TCF, instead of with the official corrected time. We call this the advantage _net of the slope_. The spread then falls to #tx.tau-net%, but #tx.n-sig-net ships still have an advantage outside their interval. The scale of the TCF thus explains part of the differences between ships, but not all of them.

The remaining advantages are not luck in a few races. We split each ship's events into two halves, alternating by year, and compare the advantages in the two halves. They correlate with $r = #tx.r-half-net$, so a ship that did well in one half tends to do well in the other. Over all its events, this gives a split-half reliability of #tx.rel-net, on a scale where 1 would mean the advantage is measured without noise.

After removing the slope, the most favoured ships are #tx.favoured, and the most disfavoured #tx.disfavoured (@fig-tcf-eval-ships). #tx.n-top10-square of the ten most favoured are square-riggers, which matches the square-rig advantage above. An advantage includes the crew as well as the rating, since a well-sailed ship also finishes ahead. The ship effects therefore show which ships keep beating the rule, but not why.

#figure(
  image("../generated/tcf_eval_ships_top.svg", width: 100%),
  caption: [The ten most favoured (top) and ten most disfavoured (bottom) of the #tx.n-ships ships with at least #tx.ship-min-events events, and _Alexander von Humboldt II_ (middle). A ship's advantage is how far ahead of its leg's average it typically finishes on corrected time. The hollow dot is the advantage on the official corrected time, the filled dot the same once we remove the over-correction (net of the calibration slope), coloured by class. The arrow between them is the part of the advantage that comes from the scale of the TCF. Most of the favoured ships are large class A square-riggers, and they stay favoured after the over-correction is removed. @fig-tcf-eval-ships-all in the appendix shows all ships, @fig-tcf-eval-ships-rig the advantages by rig.],
) <fig-tcf-eval-ships>

=== Class D Wins Too Rarely

The over-correction also shows in who wins (@fig-tcf-eval-prizes). We compare the wins and podiums (top-three places) of each group with what its share of the entries would give. In the ranking of the whole fleet over #tx.n-prize-legs legs, class D won #tx.wins-D leg against #tx.wins-exp-D expected, and took #tx.pod-D times its share of the podiums (p #tx.pod-D-p). Class C also won less than its share, #tx.win-C times its expected wins (p #tx.win-C-p). Class B won more, #tx.wins-B legs against #tx.wins-exp-B expected (p #tx.win-B-p). Class A won #tx.wins-A legs against #tx.wins-exp-A expected, which is within chance (p #tx.win-A-p). By rig, square-riggers took #tx.rig-pod-square times their share of the podiums in the whole fleet, and Bermudan rigs #tx.rig-pod-bermuda times theirs (@fig-tcf-eval-prizes-all in the appendix).

STI awards its prizes within each class. There, the rig families win close to their share, except the square-riggers, which all race in class A and take #tx.crig-pod-square times their share of its podiums (p #tx.crig-pod-square-p).

The rescaled TCF would move the podiums towards a fair share. On the clean finishes, it raises the podium share of class D from #tx.clean-pod-D-official to #tx.clean-pod-D-recal times its share of the entries, and lowers that of class B from #tx.clean-pod-B-official to #tx.clean-pod-B-recal. Class A falls only from #tx.clean-pod-A-official to #tx.clean-pod-A-recal, which is the square-rig advantage that the rescaling does not remove.

#figure(
  image("../generated/tcf_eval_prizes_counts.svg", width: 100%),
  caption: [Legs won (a) and podiums taken (b) by each class in the ranking of the whole fleet, against the number it would get if every entry had the same chance, i.e. from its share of the entries. The bracket on the grey bar is the 95% range a random order within each leg gives, so a blue bar outside it is more than chance. Class D wins far fewer legs and podiums than its share, class B more.],
) <fig-tcf-eval-prizes>

=== The TCF Is Not Biased by Weather

The weather does not change the over-correction. One standard deviation more leg-mean wind (#te.cond-wind-sd kn) changes the slope by #te.cond-wind (#te.cond-wind-lo to #te.cond-wind-hi), and one standard deviation more wave height by #te.cond-wave (#te.cond-wave-lo to #te.cond-wave-hi), over #te.cond-n-legs legs. Both intervals include zero. The length of the leg may matter a little. One standard deviation more log course distance raises the slope by #te.cond-dist (#te.cond-dist-lo to #te.cond-dist-hi), so the TCF over-corrects somewhat more on longer legs, possibly because more slow ships stop at the time limit there. This evidence is weak, since the interval only just excludes zero and it is one of three conditions we tested.
