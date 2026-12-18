// Stage 4: evaluating the TCF, methodology. Included from report.typ.
#import "tcf_common.typ": te, tx, xref, xcite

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

=== Further Checks <sec-tcf-further>
The concordance and the slope pool all ships and look at the TCF as a whole. We add three checks that other handicap systems use, which ask which ships gain, who wins, and whether a few finishes drive the slope.

*Ship effects.* The handicap statistics of World Sailing compare each boat type's average performance on the water with its rating @nordenstrom-2002. We do the same per ship. For every clean finish on a leg with at least three clean finishes, we take the log corrected time relative to the mean of its leg and average it per ship and event, since the legs of an event share a rating, a crew and a season. A ship's _advantage_ is minus the mean of its ship-event values, so it is positive when the ship finishes ahead of the fleet on corrected time. We compute it twice: as published, and net of the scale of the TCF, where we replace the corrected time by the residual of @eq-slope, i.e. the elapsed time relative to what the leg and the fitted slope predict. The standard error of an advantage comes from the spread of the ship-event values, pooled over all ships with at least two events. Because the average of a ship with few events is noisy, we shrink each advantage towards zero by the factor $tau^2 \/ (tau^2 + s_i^2)$, where $s_i$ is the ship's standard error and $tau^2$ the variance between ships, estimated by the method of moments (an empirical Bayes estimate). To test whether the advantages persist, we split each ship's events, in year order, into two alternating halves and correlate the halves across ships. We report the ships with at least #tx.ship-min-events events. An advantage mixes the rating with the crew, since a well-sailed ship also finishes ahead, so it shows which ships keep doing better or worse than the rule expects, but not why.

*Prize share.* If the TCF levels the field, every entry has the same chance of a place, so a group of ships should win in proportion to its share of the entries. Studies of age grading in running test their correction in the same way, by whether every age group reaches the top places at the same rate. For every leg we count the wins and the top-three places (_podiums_) of each class and rig family in the official ranking of the whole fleet, and of each rig family in the ranking within the class, on which STI awards the prizes. This uses all ranked finishes, including the ships scored at sea, and leaves out the 2023 sprint ranking, which ranks the same ships as the full leg. We divide a group's places by the places it would get if the order within each leg were random, i.e. its share of the leg's entries times the number of places, and sum over legs. Under a random order, a group's places in a leg follow a hypergeometric distribution, from which we draw 2,000 times for the 95% range of this ratio and a two-sided p-value. We then repeat the podium count by class on the clean finishes, once with the official corrected time and once with the rescaled TCF. A group can also win more because its crews are better, so a ratio above 1 is not by itself proof of an unfair rating.

*Robust slopes.* Least squares lets single finishes pull the slope, for example a ship that caught a wind shift or took a penalty. Nordenstrøm removes such finishes before rating boats @nordenstrom-2002, and the RYA has moved the Portsmouth Yardstick to medians for the same reason @rya-py-2025. We therefore also fit @eq-slope by least absolute deviations (a median regression with a fixed effect per leg, by iteratively reweighted least squares), after removing in two rounds the finishes more than #tx.trim-k robust standard deviations (1.4826 times the median absolute deviation of the leg) from their leg's fit, without the 10% of legs with the widest spread of residuals, and as the median of the per-leg slopes. The intervals come from the event bootstrap (#tx.n-boot resamples) for the median-based fits, and from standard errors clustered by event otherwise.
