// Stage 4: evaluating the TCF, results. Included from report.typ.
#import "tcf_common.typ": te, tx, xref, xcite

== TCF Evaluation <sec-tcf-eval-results>

Against elapsed time the TCF reaches $C("elapsed") = #te.c-elapsed$ (95% CI #te.c-elapsed-lo–#te.c-elapsed-hi): it orders the ships by speed considerably better than chance. Against corrected time, however, $C("corrected") = #te.c-corrected$ (#te.c-corrected-lo–#te.c-corrected-hi), far below the fair 0.5. In about two of every three pairs, the ship with the lower TCF finishes ahead on corrected time. The bias does not come from a few legs: #te.n-legs-below of the #te.n-legs-c legs lie below 0.5, holding #te.pct-pairs-below% of all comparable pairs (@fig-tcf-eval-scatter).

#figure(
  image("../generated/tcf_eval_scatter.svg", width: 100%),
  caption: [Concordance of the TCF per leg: with elapsed time (speed ranking, ideal 1) against
    with corrected time (fairness, ideal 0.5). Point area is the number of comparable pairs; the
    cross is the value over all legs combined, which counts every pair of ships once. The green area marks where an ideal TCF would lie, ranking the ships well by speed and leaving no order on corrected time (bounds illustrative). We censor the stopped finishes.],
) <fig-tcf-eval-scatter>

=== Robustness

Our choices on the incomplete finishes do not drive this (@fig-tcf-eval-robustness in the appendix). Dropping the stopped ships instead of censoring them gives $C("corrected") = #te.c-a$ (#te.c-a-lo–#te.c-a-hi). Counting the retired ships as slower than every finisher, the most favourable assumption for the TCF, gives #te.c-c (#te.c-c-lo–#te.c-c-hi). Within classes, where STI awards the prizes, the over-correction is weaker but still clear, #te.c-e (#te.c-e-lo–#te.c-e-hi) against #te.c-f between classes. The text-layer rows alone give #te.c-d, so the OCR does not drive the result, and leaving out one event at a time keeps $C("corrected")$ between #te.loo-lo and #te.loo-hi. In every variant the 95% interval lies below 0.5.

=== Calibration Slope

Our main finding is that the TCF scale is around twice as wide as it should be. The calibration slope is $b = #te.b$ (#te.b-lo to #te.b-hi), flatter than the exact $-1$ (@fig-tcf-eval-slope-explainer). Within classes it is #te.b-class (#te.b-class-lo to #te.b-class-hi), and the censored regression, which keeps #te.n-tobit-censored stopped ships (fewer than in the concordance, since it needs at least two clean finishes per leg to estimate the leg's intercept), gives #te.b-tobit. A ship rated 10% faster is thus only about #te.speedup% faster on the water, while the correction assumes 9.1%. A correct scale, with a slope of $-1$, is the current TCF raised to the power $#te.b-neg$: a ship now rated 0.80 against a ship rated 1.00 would get a rating of about #te.tcf80-recal instead. Rescaling the ratings this way, with $b$ estimated with the ship's own event left out, raises $C("corrected")$ from #te.c-official to #te.c-recal, close to the fair 0.5. (Both are on the clean finishes only.) The rescaling changes the results considerably. Within a class, it changes the winner in #te.pct-class-winner% of the #te.n-class-groups class results with at least three clean finishes, and the top three in #te.pct-class-podium%, although the order as a whole stays similar (median Kendall's $tau = #te.tau-class$). In the whole fleet, it changes the winner on #te.n-fleet-winner of #te.n-fleet legs. Of the #te.n-legs-slope legs with at least eight finishers, #te.n-legs-over have a slope between $-1$ and 0 (@fig-tcf-eval-slopes in the appendix). The most recent legs are closer to fair: the median slope is #te.b-median-late for the #te.n-legs-late legs since 2022, against #te.b-median-early before.

#figure(
  image("../generated/tcf_eval_slope_explainer.svg", width: 100%),
  placement: top,
  caption: [The calibration slope. Each grey dot is a clean finish, with log TCF and log elapsed time relative to the average of its leg. An exact TCF ($b = -1$, dashed) would put the ships on the line where a 10% higher TCF means 10% less time. The estimated slope ($b = #te.b$, least squares) is flatter, so high-TCF ships are not as much faster as their TCF assumes, which is over-correction. The thin lines are the alternative estimators of the same slope reported in the text (within classes, censored, least absolute deviations, trimmed, without the widest-spread legs and as the median of the per-leg slopes), which all lie close to it. A steeper slope ($b = -1.5$, illustrative) would be under-correction.],
) <fig-tcf-eval-slope-explainer>

The slope differs between classes (@fig-tcf-eval-groups). The modern yachts of classes D (#te.b-D) and C (#te.b-C) are closest to exact, the square-riggers and traditional rigs of classes A (#te.b-A) and B (#te.b-B) furthest from it. Over time the slope stays between #te.b-era2 and #te.b-era1 until 2019, with overlapping intervals, and only moves clearly for 2022–25, to #te.b-era4 (#te.b-era4-lo to #te.b-era4-hi). This suggests that STI changed the rule of rating after the 2020–21 break. We have not been able to confirm this, since STI does not publish the rule.

#figure(
  image("../generated/tcf_eval_groups.svg", width: 100%),
  caption: [Calibration slope within leg and class, per class (top) and per period (bottom), with
    95% intervals clustered by event. Dashed: exact correction; solid: all classes and years.],
) <fig-tcf-eval-groups>

The slope does not rest on a few outlying finishes (@fig-tcf-eval-slope-robust in the appendix): by least absolute deviations it is #tx.b-lad (#tx.b-lad-lo to #tx.b-lad-hi), and with outliers trimmed, without the widest-spread legs and as the median of the per-leg slopes #tx.b-trim, #tx.b-spread and #tx.b-median, all close to the least-squares #te.b and far from $-1$.

=== Advantaged and Disadvantaged Vessels

The annotated rig types cover #te.pct-rig% of the clean finishes (#te.n-rig in the regression). Against Bermudan rigs in the same leg, square-riggers finish about #te.rig-square% and gaff and topsail rigs about #te.rig-gaff% better on corrected time.

With log TCF in the model, the gaff coefficient drops to #te.rig-gaff-tcf (#te.rig-gaff-tcf-lo to #te.rig-gaff-tcf-hi), so the gaff advantage disappears: it is entirely the over-correction, acting through these ships' low TCFs. Square-riggers keep about #te.rig-square-tcf% (#te.rig-square-tcf-lo–#te.rig-square-tcf-hi%), so they gain somewhat more than their TCF alone explains (@fig-tcf-eval-rig). The length itself has almost no effect on corrected time once the rig is in the model, with a coefficient of #te.rig-loa on log LOA.

#figure(
  image("../generated/tcf_eval_rig.svg", width: 100%),
  caption: [Effect of rig family (against Bermudan rigs) and log LOA on log corrected time, with a
    fixed effect per leg, without and with log TCF in the model. Negative means favoured; $-0.10$ is
    about 10% less corrected time. 95% intervals clustered by event.],
) <fig-tcf-eval-rig>

=== Ship Effects

Ships differ in how they fare on corrected time by more than chance explains. Of the #tx.n-ships ships with at least #tx.ship-min-events events, #tx.n-sig-raw have an advantage as published whose 95% interval excludes zero, where chance alone would give about #tx.n-sig-expected. The spread between ships, $tau$, is #tx.tau-raw% of the corrected time. Net of the slope it falls to #tx.tau-net%, and #tx.n-sig-net ships still lie outside their interval, so the scale of the TCF explains part of the differences, but not all. The advantages persist over time: the two halves of the ships' events correlate with $r = #tx.r-half-net$ net of the slope, a split-half reliability of #tx.rel-net. Net of the slope, the most favoured ships are #tx.favoured, and the most disfavoured #tx.disfavoured (@fig-tcf-eval-ships). #tx.n-top10-square of the ten most favoured are square-riggers, in line with the square-rig advantage above.

#figure(
  image("../generated/tcf_eval_ships.svg", width: 100%),
  caption: [Advantage of each ship with at least #tx.ship-min-events events, net of the calibration slope and shrunk towards zero, with 95% intervals (grey). Hollow: the same ship as published, i.e. on the official corrected time. Positive means the ship finishes ahead of the fleet on corrected time.],
) <fig-tcf-eval-ships>

=== Prize Share

The over-correction also shows in who wins (@fig-tcf-eval-prizes). Over the #tx.n-prize-legs legs, class D ships won #tx.wins-D leg in the whole fleet, against #tx.wins-exp-D expected from their share of the entries, and took #tx.pod-D times their share of the podiums (p #tx.pod-D-p). Class C won less than its share as well (#tx.win-C times, p #tx.win-C-p), while class B won more, #tx.wins-B legs against #tx.wins-exp-B expected (p #tx.win-B-p). Class A's #tx.wins-A wins against #tx.wins-exp-A expected (p #tx.win-A-p) lie within chance. By rig, square-riggers took #tx.rig-pod-square times their share of the podiums in the fleet, and Bermudan rigs #tx.rig-pod-bermuda. Within a class, where STI awards the prizes, the rig families are close to their share, except the square-riggers, which all race in class A and take #tx.crig-pod-square times their share of its podiums (p #tx.crig-pod-square-p). On the clean finishes, the rescaled TCF raises the podium share of class D from #tx.clean-pod-D-official to #tx.clean-pod-D-recal times its share of the entries and lowers that of class B from #tx.clean-pod-B-official to #tx.clean-pod-B-recal, while class A falls only from #tx.clean-pod-A-official to #tx.clean-pod-A-recal, which is the square-rig advantage the rescaling does not remove.

#figure(
  image("../generated/tcf_eval_prizes.svg", width: 100%),
  caption: [Wins and podiums (top three) per leg, divided by the number expected from each group's share of the entries, in the ranking of the whole fleet (top, middle) and within the class (bottom). Grey: the 95% range under a random order within each leg. Logarithmic axis; 1 means a fair share.],
) <fig-tcf-eval-prizes>

=== Effect of Conditions

The over-correction does not depend on the weather. Per standard deviation of the leg-mean wind (#te.cond-wind-sd kn) the slope changes by #te.cond-wind (#te.cond-wind-lo to #te.cond-wind-hi), and per standard deviation of the wave height by #te.cond-wave (#te.cond-wave-lo to #te.cond-wave-hi), on #te.cond-n-legs legs; both intervals include zero. Per standard deviation of the log course distance the slope rises by #te.cond-dist (#te.cond-dist-lo to #te.cond-dist-hi), so the TCF over-corrects somewhat more on longer legs, possibly because more slow ships hit the time limit there. This evidence is weak, since the interval only just excludes zero and it is one of three conditions we tested.
