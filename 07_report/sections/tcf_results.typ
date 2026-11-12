// TCF evaluation, results. Included from the Results section of report.typ.
#import "tcf_common.typ": te, xref, xcite

== TCF Evaluation Results <sec-tcf-eval-results>

Against elapsed time the TCF reaches $C = #te.c-elapsed$ (95% CI #te.c-elapsed-lo–#te.c-elapsed-hi): it orders the ships by speed considerably better than chance. Against corrected time, however, $C = #te.c-corrected$ (#te.c-corrected-lo–#te.c-corrected-hi), far below the fair 0.5. In about two of every three pairs, the ship with the lower TCF finishes ahead on corrected time. The bias is not carried by a few legs: #te.n-legs-below of the #te.n-legs-c legs lie below 0.5, holding #te.pct-pairs-below% of all comparable pairs (@fig-tcf-eval-scatter).

#figure(
  image("../generated/tcf_eval_scatter.svg", width: 100%),
  caption: [Concordance of the TCF per leg: with elapsed time (speed ranking, ideal 1) against
    with corrected time (fairness, ideal 0.5). Point area is the number of comparable pairs; the
    cross is the pooled value. Stopped finishes are censored.],
) <fig-tcf-eval-scatter>

=== Robustness

The concordance with corrected time depends on how we treat the ships that did not sail the whole leg (@sec-tcf-censoring). We therefore repeat it under the alternatives to our choices (@fig-tcf-eval-robustness):

- *Dropping instead of censoring.* Leaving the stopped ships out, the option we argued against, gives $C = #te.c-a$ (#te.c-a-lo–#te.c-a-hi) instead of #te.c-corrected. The difference is in the direction we expected, since the dropped ships are mostly slow, but it is small.
- *Including retirements.* Retired ships have no time and are not in the main analysis. Counting them as censored at infinity, i.e. as slower than every finisher, gives $C = #te.c-c$ (#te.c-c-lo–#te.c-c-hi). This is the most favourable assumption for the TCF we can make about them, and C stays well below 0.5.

All pairs so far compare ships across the whole fleet, while prizes are awarded within a class. Restricting the comparison to pairs of the same class gives $C = #te.c-e$ (#te.c-e-lo–#te.c-e-hi), against #te.c-f for pairs of different classes. The over-correction is weaker within a class, but still clear. In every variant the 95% interval lies below 0.5.

#figure(
  image("../generated/tcf_eval_robustness.svg", width: 100%),
  caption: [Pooled C of TCF vs corrected time with 95% event-bootstrap intervals. B is the main
    specification. A drops stopped finishes instead of censoring them; C adds retirements as
    censored; D and E restrict to pairs within and between classes.],
) <fig-tcf-eval-robustness>

*The TCF scale is about twice too wide.* The calibration slope is $b = #te.b$ (#te.b-lo to #te.b-hi). Within classes it is #te.b-class (#te.b-class-lo to #te.b-class-hi), and the censored regression, which keeps #te.n-tobit-censored stopped ships, gives #te.b-tobit. A ship rated 10% faster is thus only about #te.speedup% faster on the water, while the correction assumes 9.1%. Of the #te.n-legs-slope legs with at least eight finishers, #te.n-legs-over have a slope between $-1$ and 0 (@fig-tcf-eval-slopes). The most recent legs are closer to fair: the median slope is #te.b-median-late for the #te.n-legs-late legs since 2022, against #te.b-median-early before.

#figure(
  image("../generated/tcf_eval_slopes.svg", width: 100%),
  caption: [Calibration slope $b$ of each leg with at least eight clean finishers, by year (point
    area: finishers). $-1$ is exact correction; the solid line is the pooled slope.],
) <fig-tcf-eval-slopes>

*Class and period.* The slope differs between classes (@fig-tcf-eval-groups). Class D, the modern yachts, is closest to fair at #te.b-D, followed by C at #te.b-C. Classes A and B, the square-riggers and the traditional rigs, are furthest from it at #te.b-A and #te.b-B. Over time the slope stays between #te.b-era2 and #te.b-era1 until 2019, with overlapping intervals, and only moves clearly for 2022–25, to #te.b-era4 (#te.b-era4-lo to #te.b-era4-hi). This suggests that the rule of rating was changed after the 2020–21 break. We have not been able to confirm this, since the rule is not published.

#figure(
  image("../generated/tcf_eval_groups.svg", width: 100%),
  caption: [Calibration slope within leg and class, per class (top) and per period (bottom), with
    95% intervals clustered by event. Dashed: exact correction; solid: all classes and years.],
) <fig-tcf-eval-groups>

*Who gains.* Rig is known for #te.pct-rig% of the clean finishes (#te.n-rig in the regression). Against Bermudan rigs in the same leg:
- *Square-riggers* finish about #te.rig-square% better on corrected time.
- *Gaff and topsail rigs* finish about #te.rig-gaff% better.
- *Length* adds nothing once the rig is known (#te.rig-loa).

With log TCF in the model, the gaff coefficient drops to #te.rig-gaff-tcf (#te.rig-gaff-tcf-lo to #te.rig-gaff-tcf-hi), so the gaff advantage disappears: it is entirely the over-correction, acting through these ships' low TCFs. Square-riggers keep about #te.rig-square-tcf% (#te.rig-square-tcf-lo–#te.rig-square-tcf-hi%), so they gain somewhat more than their TCF alone explains (@fig-tcf-eval-rig).

#figure(
  image("../generated/tcf_eval_rig.svg", width: 100%),
  caption: [Effect of rig family (against Bermudan rigs) and log LOA on log corrected time, with a
    fixed effect per leg, without and with log TCF in the model. Negative is favoured; $-0.10$ is
    about 10% less corrected time. 95% intervals clustered by event.],
) <fig-tcf-eval-rig>

*Not a matter of weather.* One explanation for an over-correction would be conditions: a fixed TCF cannot fit both light and heavy air. We find no sign of this. Per standard deviation of mean wind (#te.cond-wind-sd kn), the slope changes by #te.cond-wind (#te.cond-wind-lo to #te.cond-wind-hi). For wave height the change is #te.cond-wave (#te.cond-wave-lo to #te.cond-wave-hi), and for log leg length #te.cond-dist (#te.cond-dist-lo to #te.cond-dist-hi), on #te.cond-n-legs legs. The TCF is not right in some weather and wrong in other weather; its scale is too wide throughout.

*Limitations.*
- *Weather measure.* Wind and waves at the start and finish points are a coarse measure of what a fleet sailed through.
- *Unexplained square-rig advantage.* The rig regression covers only the annotated vessels, and rig and TCF are closely linked, so the remaining square-rig advantage is an estimate with a wide interval.
- *Penalties.* Penalties are not in the database. They raise a ship's corrected time without changing its speed, which pulls the corrected-time results slightly towards over-correction. Only a few ships are affected.
