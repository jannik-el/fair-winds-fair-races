// Stage 4: evaluating the TCF, methodology. Included from report.typ.
#import "tcf_common.typ": te, xref, xcite

The fourth stage answers our first research question: does the TCF level the playing field?

== TCF Evaluation Methodology

A rule of rating levels the playing field if it does two things. It has to know which ships are fast, so that the TCF follows their speed, and after the correction it should leave no trace of that knowledge: a ship's physical characteristics should then carry no information about where it finishes. We measure the first with $C("elapsed")$ and the second with $C("corrected")$.

To evaluate if the TCF is successful in both, we measured how well the TCF ranks ships, using the concordance index (Harrell's C), the standard measure of ranking quality for survival data @harrell-1982.
We compute C against a time $T$, either the elapsed or the corrected time, over the pairs of ships $i, j$ in one leg. A pair is comparable when we know that ship $i$'s time is shorter than ship $j$'s,

$ w_(i j)(T) = delta_i thin bb(1)[T_i < T_j] , $ <eq-comparable>

where $bb(1)[dot]$ is 1 when the condition holds and 0 otherwise, and $delta_i = 1$ when ship $i$'s time is observed and 0 when it is censored (see below). A comparable pair is concordant when the faster ship $i$ also has the higher TCF.

$ n_"comparable" (T) &= sum_(i, j) w_(i j)(T) , \
  n_"concordant" (T) &= sum_(i, j) w_(i j)(T) thin bb(1)["TCF"_i > "TCF"_j] , \
  n_"tied" (T) &= sum_(i, j) w_(i j)(T) thin bb(1)["TCF"_i = "TCF"_j] . $

C is then the share of comparable pairs that the TCF puts in the right order, with a tie in TCF counting half:

$ C(T) = (n_"concordant" (T) + 1/2 thin n_"tied" (T)) / (n_"comparable" (T)) . $ <eq-concordance>

To pool over legs, we sum the counts over all legs before dividing.

In order to evaluate the claim if the TCF knows which ships are fast, we compute $C("elapsed")$. A perfect speed ranking gives $C("elapsed") = 1$, and a TCF unrelated to speed gives $C("elapsed") = 0.5$.

We also use this metric to evaluate the claims if the correction is fair, $C("corrected")$. A fair TCF leaves no ordering behind, so the target is $C("corrected") = 0.5$. Below 0.5, ships with a low TCF finish ahead on corrected time and the correction is too strong (over-correction), and above 0.5 it is too weak.

=== Censoring <sec-tcf-censoring>

About a third of the finishes stopped at the time limit (see #xref(<sec-race-times>, [Data section])). For these ships we do not know the elapsed time, only that it is at least the time to the limit. Rather than dropping them, which would remove mostly slow ships, we treat them as right-censored. A censored ship can be the slower ship of a pair but never the faster one, and we never compare two censored ships. For corrected time we censor a stopped ship at TCF $times$ its elapsed time, the lowest corrected time it could have reached. Its official corrected time is distance-based #xcite(<sti-rules-2025>, [rule 20.3], [(STI racing rule 20.3)]) and we do not use it. A stopped ship can only enter when it has a TCF, i.e. a printed rating or a clean finish in another leg of the same event. In total the concordance therefore uses #te.n-clean clean and #te.n-censored censored finishes with a TCF, on the #te.n-legs legs of #te.n-events events that have at least one such finish. We compute C per leg and pool it by summing pairs over legs. The 95% intervals come from a bootstrap that resamples whole events (2,000 resamples), since the legs of one event share ships and ratings. To test how robust $C("corrected")$ is, we repeat it without the censored ships, with the retired ships as censored, on the text-layer rows only, within and between classes, and leaving out one event at a time.

=== Calibration Slope
Using $C("corrected")$ we can evaluate if the TCF over- or under-corrects a vessels performance, however in order to evaluate by how much, we use a calibration slope method. This method looks at how elapsed time scales with the TCF. Since corrected time is TCF $times$ elapsed time, an exact TCF would give every ship in a leg the same corrected time apart from noise, so the elapsed time would be inversely proportional to the TCF. Within a leg $r$ we therefore fit

$ log("elapsed"_(i r)) = alpha_r + b log("TCF"_i) + epsilon_(i r) , $ <eq-slope>

where $i$ indexes the ships in leg $r$, $alpha_r$ is the leg's intercept (the typical log elapsed time on that leg, which absorbs its length and weather), $b$ is the calibration slope, and $epsilon_(i r)$ is the error term: how much faster or slower ship $i$ sailed than its TCF predicts. An exact TCF gives $b = -1$. A slope between $-1$ and 0 means the TCF spreads the ships further apart than their speeds differ, i.e. over-correction and a slope below $-1$ means it does not spread them far enough, i.e. under-correction (@fig-tcf-eval-slope-explainer). We fit $b$ by least squares with a fixed effect $alpha_r$ per leg, on clean finishes, with standard errors per event. We further extend this model into two variants: one with a fixed effect per leg and class, which compares ships only within the class, and a censored (Tobit) regression that keeps the stopped ships as right-censored. This allows us to evaluate the correction between classes, and what effect leaving out the ships stopped at the time limit has on the model. We also fit the slope on each leg with at least eight clean finishes, to see whether the pooled slope holds across legs and over time.

If the slope differs from $-1$, a TCF with the right scale is the current TCF raised to the power $-b$. To test this, we rescale every TCF this way, with $b$ fitted on the other events only, recompute the corrected times and $C("corrected")$, and count how often the winner and the top three of a leg change, both in the fleet and within each class.

#figure(
  image("../generated/tcf_eval_slope_explainer.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [The Calbiration Slope. Each grey dot is a clean finish, with log TCF and log time relative to the average of its leg. (a) Log elapsed time: an exact TCF ($b = -1$,dashed) would put the ships on the line where a 10% higher TCF means 10% less time. Our fitted slope ($b = #te.b$) is flatter, so high-TCF ships are not as much faster as their TCF assumes: over-correction. A steeper slope ($b = -1.5$, illustrative) would be under-correction. (b) The same on log corrected time, which adds log TCF to log elapsed, so each slope becomes $b + 1$.],
) <fig-tcf-eval-slope-explainer>

=== Advantaged and Disadvantaged Vessels
We repeat the slope per class and per period, within leg and class. To see which ships gain, we regress the log corrected time on rig family (square-rigged, gaff or topsail, Bermudan as reference; from the annotated rig types) and log LOA, with a fixed effect per leg. The families group the rig types by their main sails, so they differ from the groups in #xref(<fig-rig-tree>, [the annotation]), which go by how many square sails a ship carries: the brigantine and barquentine count as square-rigged, the topsail schooner, whose main sails are gaff sails, as gaff, and the ketch and yawl as Bermudan, although a few of them carry gaff sails. We run the regression once without and once with log TCF: if an advantage disappears once the TCF is in the model, it is the over-correction showing through that group's low TCFs. Finally we add an interaction between log TCF and the conditions on a leg: mean wind and wave height (ERA5 at the start and finish points, averaged over the hours of the leg) and the log course distance (#xref(<sec-leg-distances>, [Data section])). Its coefficient is the change in $b$ per standard deviation of the condition.
