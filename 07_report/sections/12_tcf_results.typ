// TCF evaluation, results. Included from the Results section of report.typ.
#import "tcf_common.typ": te, tx, xref, xcite

== TCF Evaluation Results <sec-tcf-eval-results>

Against elapsed time the TCF reaches $C("elapsed") = #te.c-elapsed$ (95% CI #te.c-elapsed-lo–#te.c-elapsed-hi): it orders the ships by speed considerably better than chance. Against corrected time, however, $C("corrected") = #te.c-corrected$ (#te.c-corrected-lo–#te.c-corrected-hi), far below the fair 0.5. In about two of every three pairs, the ship with the lower TCF finishes ahead on corrected time. The TCF does level the field, but it overshoots: it tilts the field towards the ships with a low TCF, the slower traditional ships. The bias does not come from a few legs: #te.n-legs-below of the #te.n-legs-c legs lie below 0.5, holding #te.pct-pairs-below% of all comparable pairs (@fig-tcf-eval-scatter).

#figure(
  image("../generated/tcf_eval_scatter.svg", width: 100%),
  caption: [Concordance of the TCF per leg: with elapsed time (speed ranking, ideal 1) against
    with corrected time (fairness, ideal 0.5). Point area is the number of comparable pairs; the
    cross is the pooled value. We censor the stopped finishes.],
) <fig-tcf-eval-scatter>

=== Robustness

The concordance with corrected time depends on how we treat the ships that did not sail the whole leg (@sec-tcf-censoring). We therefore repeat it under the alternatives to our choices (@fig-tcf-eval-robustness).

Leaving the stopped ships out instead of censoring them, the option we argued against, gives $C("corrected") = #te.c-a$ (#te.c-a-lo–#te.c-a-hi) instead of #te.c-corrected. The difference is in the direction we expected, since the dropped ships are mostly slow, but it is small.

Retired ships have no time and are not in the main analysis. Counting them as censored at infinity, i.e. as slower than every finisher, gives $C("corrected") = #te.c-c$ (#te.c-c-lo–#te.c-c-hi). This is the most favourable assumption for the TCF we can make about them, and $C("corrected")$ stays well below 0.5.

All pairs compare ships across the whole fleet, while STI awards the prizes within a class. Restricting the comparison to pairs of the same class gives $C("corrected") = #te.c-e$ (#te.c-e-lo–#te.c-e-hi), against #te.c-f for pairs of different classes. The over-correction is weaker within a class, but still clear. Using only the rows read from the PDF text layer, i.e. leaving out the OCR rows, gives #te.c-d (#te.c-d-lo–#te.c-d-hi) on #te.n-events-d events, so the OCR does not drive the result. Leaving out one event at a time, $C("corrected")$ stays between #te.loo-lo and #te.loo-hi. In every variant the 95% interval lies below 0.5.

#figure(
  image("../generated/tcf_eval_robustness.svg", width: 100%),
  caption: [Pooled $C("corrected")$ with 95% event-bootstrap intervals. The main method censors
    stopped finishes; the alternatives drop them instead, add retirements as censored, or
    restrict to pairs within or between classes.],
) <fig-tcf-eval-robustness>

=== Calibration Slope

Our main finding is that the TCF scale is around twice as wide as it should be. The calibration slope is $b = #te.b$ (#te.b-lo to #te.b-hi). Within classes it is #te.b-class (#te.b-class-lo to #te.b-class-hi), and the censored regression, which keeps #te.n-tobit-censored stopped ships (fewer than in the concordance, since it needs at least two clean finishes per leg to estimate the leg's intercept), gives #te.b-tobit. A ship rated 10% faster is thus only about #te.speedup% faster on the water, while the correction assumes 9.1%. A correct scale, with a slope of $-1$, is the current TCF raised to the power $#te.b-neg$: a ship now rated 0.80 against a ship rated 1.00 would get a rating of about #te.tcf80-recal instead. Rescaling the ratings this way, with $b$ estimated with the ship's own event left out, raises $C("corrected")$ from #te.c-official to #te.c-recal, close to the fair 0.5. Both values are on the clean finishes only, which is why the starting value is #te.c-official rather than the #te.c-corrected of the main analysis. The rescaling changes the results considerably. Within a class, it changes the winner in #te.pct-class-winner% of the #te.n-class-groups class results with at least three clean finishes, and the top three in #te.pct-class-podium%, although the order as a whole stays similar (median Kendall's $tau = #te.tau-class$). In the whole fleet, it changes the winner on #te.n-fleet-winner of #te.n-fleet legs. Of the #te.n-legs-slope legs with at least eight finishers, #te.n-legs-over have a slope between $-1$ and 0 (@fig-tcf-eval-slopes). The most recent legs are closer to fair: the median slope is #te.b-median-late for the #te.n-legs-late legs since 2022, against #te.b-median-early before.

#figure(
  image("../generated/tcf_eval_slopes.svg", width: 100%),
  caption: [Calibration slope $b$ of each leg with at least eight clean finishers, by year (point
    area: finishers). $-1$ is exact correction; the solid line is the pooled slope.],
) <fig-tcf-eval-slopes>

The slope differs between classes (@fig-tcf-eval-groups). Both Class C and D, the modern yachts, are fairest with the D class scoring #te.b-D, followed by C at #te.b-C. Classes A and B, the square-riggers and the traditional rigs, are furthest from it at #te.b-A and #te.b-B. Over time the slope stays between #te.b-era2 and #te.b-era1 until 2019, with overlapping intervals, and only moves clearly for 2022–25, to #te.b-era4 (#te.b-era4-lo to #te.b-era4-hi). This suggests that STI changed the rule of rating after the 2020–21 break. We have not been able to confirm this, since STI does not publish the rule.

#figure(
  image("../generated/tcf_eval_groups.svg", width: 100%),
  caption: [Calibration slope within leg and class, per class (top) and per period (bottom), with
    95% intervals clustered by event. Dashed: exact correction; solid: all classes and years.],
) <fig-tcf-eval-groups>

The slope does not rest on a few outlying finishes (@fig-tcf-eval-slope-robust). Fitted by least absolute deviations it is #tx.b-lad (#tx.b-lad-lo to #tx.b-lad-hi). Trimming the #tx.n-trim outlying finishes (#tx.pct-trim% of #tx.n-rob) gives #tx.b-trim, dropping the #tx.n-wide legs with the widest spread #tx.b-spread, and the median of the per-leg slopes is #tx.b-median (#tx.b-median-lo to #tx.b-median-hi). Every variant lies close to the least-squares #te.b and far from $-1$.

#figure(
  image("../generated/tcf_eval_slope_robust.svg", width: 100%),
  caption: [Calibration slope under the robust variants of @sec-tcf-further, with 95% intervals (event bootstrap for the median-based fits, clustered by event otherwise; none for the censored fit). Dashed: exact correction.],
) <fig-tcf-eval-slope-robust>

=== Advantaged and Disadvantaged Vessels

We know the rig type of the annotated vessels, which covers #te.pct-rig% of the clean finishes (#te.n-rig in the regression). 
We compare the following against Bermudan rigs in the same leg:
- *Square-riggers* finish about #te.rig-square% better on corrected time.
- *Gaff and topsail rigs* finish about #te.rig-gaff% better on corrected time.

With log TCF in the model, the gaff coefficient drops to #te.rig-gaff-tcf (#te.rig-gaff-tcf-lo to #te.rig-gaff-tcf-hi), so the gaff advantage disappears: it is entirely the over-correction, acting through these ships' low TCFs. Square-riggers keep about #te.rig-square-tcf% (#te.rig-square-tcf-lo–#te.rig-square-tcf-hi%), so they gain somewhat more than their TCF alone explains (@fig-tcf-eval-rig). The length itself has almost no effect on corrected time once the rig is in the model, with a coefficient of #te.rig-loa on log LOA.

#figure(
  image("../generated/tcf_eval_rig.svg", width: 100%),
  caption: [Effect of rig family (against Bermudan rigs) and log LOA on log corrected time, with a
    fixed effect per leg, without and with log TCF in the model. Negative means favoured; $-0.10$ is
    about 10% less corrected time. 95% intervals clustered by event.],
) <fig-tcf-eval-rig>

=== Ship Effects

Ships differ in how they fare on corrected time, by more than chance explains. Of the #tx.n-ships ships with at least #tx.ship-min-events events, #tx.n-sig-raw have an advantage as published whose 95% interval excludes zero, where chance alone would give about #tx.n-sig-expected. The spread between ships, $tau$, is #tx.tau-raw% of the corrected time. Net of the slope it falls to #tx.tau-net%, and #tx.n-sig-net ships still lie outside their interval, so the scale of the TCF explains part of the differences, but not all. The advantages persist over time: the two halves of the ships' events correlate with $r = #tx.r-half-net$ net of the slope, a split-half reliability of #tx.rel-net. Net of the slope, the most favoured ships are #tx.favoured, and the most disfavoured #tx.disfavoured (@fig-tcf-eval-ships). #tx.n-top10-square of the ten most favoured are square-riggers, in line with the square-rig advantage above. Since an advantage includes the crew, we cannot say that these ships are mis-rated, only that they keep doing better or worse on corrected time than the rule expects.

#figure(
  image("../generated/tcf_eval_ships.svg", width: 100%),
  caption: [Advantage of each ship with at least #tx.ship-min-events events, net of the calibration slope and shrunk towards zero, with 95% intervals (grey). Hollow: the same ship as published, i.e. on the official corrected time. Positive means the ship finishes ahead of the fleet on corrected time.],
) <fig-tcf-eval-ships>

=== Prize Share

The over-correction also shows in who wins (@fig-tcf-eval-prizes). Over the #tx.n-prize-legs legs, class D ships won #tx.wins-D leg in the whole fleet, against #tx.wins-exp-D expected from their share of the entries, and took #tx.pod-D times their share of the podiums (p #tx.pod-D-p). Class C won less than its share as well (#tx.win-C times, p #tx.win-C-p), while classes A and B won more, class B #tx.wins-B legs against #tx.wins-exp-B expected (p #tx.win-B-p). By rig, square-riggers took #tx.rig-pod-square times their share of the podiums in the fleet, and Bermudan rigs #tx.rig-pod-bermuda. Within a class, where STI awards the prizes, the rig families are close to their share, except the square-riggers, which all race in class A and take #tx.crig-pod-square times their share of its podiums (p #tx.crig-pod-square-p). On the clean finishes, the rescaled TCF raises the podium share of class D from #tx.clean-pod-D-official to #tx.clean-pod-D-recal times its share of the entries and lowers that of class B from #tx.clean-pod-B-official to #tx.clean-pod-B-recal, while class A stays at #tx.clean-pod-A-recal, which is the square-rig advantage the rescaling does not remove.

#figure(
  image("../generated/tcf_eval_prizes.svg", width: 100%),
  caption: [Wins and podiums (top three) per leg, divided by the number expected from each group's share of the entries, in the ranking of the whole fleet (top, middle) and within the class (bottom). Grey: the 95% range under a random order within each leg. Logarithmic axis; 1 means a fair share.],
) <fig-tcf-eval-prizes>

=== Effect of Conditions

One explanation for an over-correction could be conditions, and one can argue that a fixed TCF cannot fit both light and heavy air. However, we find no sign of this for the weather. Per standard deviation of the leg-mean wind (the mean over all hours of the leg at the start and finish points, #te.cond-wind-sd kn), the slope changes by #te.cond-wind (#te.cond-wind-lo to #te.cond-wind-hi), and for the leg-mean wave height by #te.cond-wave (#te.cond-wave-lo to #te.cond-wave-hi), on #te.cond-n-legs legs. Both intervals include zero, so the TCF over-corrects to the same degree in light and in heavy weather. The length of the leg, however, does show an effect. Per standard deviation of the log course distance, the slope rises by #te.cond-dist (#te.cond-dist-lo to #te.cond-dist-hi), i.e. towards 0, so the TCF over-corrects more on longer legs. This evidence is weak, since the interval only just excludes zero and it is one of three conditions we tested. A possible explanation is that more of the slow ships hit the time limit on the long legs, so that only the faster part of their fleet has a real elapsed time. In general we therefore attribute the over-correction not to the conditions, but rather, as previously shown, to a TCF scale that is too wide. 

We will however concede that these findings have some limitations. Wind and waves at the start and finish points are a coarse measure of what a fleet sailed through. The rig regression covers only the annotated vessels, and rig and TCF go closely together, so the remaining square-rig advantage is an estimate with a wide interval. Finally, the scraped results do not record penalties. They raise a ship's corrected time without changing its speed, which pulls the corrected-time results slightly towards over-correction, although this would affect only a few ships.
